"""Antrean job, worker tunggal, dan pembersih TTL. Status disimpan di memori."""
import logging
import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from app.bicubic import bicubic
from app.config import Settings
from app.evaluation import evaluasi, ke_json
from app.storage import Storage
from app.upscaler import SCALE, Upscaler

log = logging.getLogger("upscaler")


class AntreanPenuh(Exception):
    pass


@dataclass
class Job:
    id: str
    model: str
    compare: bool
    input_width: int
    input_height: int
    img: Optional[np.ndarray] = field(default=None, repr=False)  # dibuang setelah diproses
    status: str = "queued"
    output_width: Optional[int] = None
    output_height: Optional[int] = None
    duration_seconds: Optional[float] = None
    error: Optional[str] = None
    selesai_pada: Optional[float] = None
    jenis: str = "upscale"  # "upscale" atau "evaluate"
    models: tuple = ()  # model yang dievaluasi (hanya untuk jenis "evaluate")
    hasil_evaluasi: Optional[dict] = None


class JobManager:
    def __init__(self, upscaler: Upscaler, storage: Storage, settings: Settings,
                 interval_bersih=60.0):
        self.upscaler = upscaler
        self.storage = storage
        self.settings = settings
        self.interval_bersih = interval_bersih

        self._jobs = {}
        self._lock = threading.Lock()
        self._antrean = queue.Queue(maxsize=settings.max_queue)
        self._stop = threading.Event()
        self._threads = []

    # ---- siklus hidup ----
    def start(self):
        for target, nama in ((self._worker, "worker"), (self._pembersih, "pembersih")):
            t = threading.Thread(target=target, name=nama, daemon=True)
            t.start()
            self._threads.append(t)

    def stop(self):
        self._stop.set()
        for t in self._threads:
            t.join(timeout=5)

    # ---- dipakai endpoint ----
    def submit(self, img, model, compare):
        tinggi, lebar = img.shape[:2]
        return self._masukkan(Job(id=uuid.uuid4().hex, model=model, compare=compare,
                                  input_width=lebar, input_height=tinggi, img=img))

    def submit_evaluasi(self, img, models):
        tinggi, lebar = img.shape[:2]
        return self._masukkan(Job(id=uuid.uuid4().hex, model="+".join(models), compare=True,
                                  input_width=lebar, input_height=tinggi, img=img,
                                  jenis="evaluate", models=tuple(models)))

    def _masukkan(self, job):
        with self._lock:
            self._jobs[job.id] = job
        try:
            self._antrean.put_nowait(job)
        except queue.Full:
            with self._lock:
                self._jobs.pop(job.id, None)
            raise AntreanPenuh()
        return job

    def get(self, job_id):
        with self._lock:
            return self._jobs.get(job_id)

    @property
    def panjang_antrean(self):
        return self._antrean.qsize()

    # ---- thread latar ----
    def _worker(self):
        while not self._stop.is_set():
            try:
                job = self._antrean.get(timeout=0.5)
            except queue.Empty:
                continue
            self._proses(job)

    def _proses(self, job):
        job.status = "processing"
        mulai = time.perf_counter()
        try:
            if job.jenis == "evaluate":
                metode = {f"ai_{m}": (lambda lr, m=m: self.upscaler.upscale(lr, m))
                          for m in job.models}
                job.hasil_evaluasi = ke_json(evaluasi(job.img, metode))
                job.duration_seconds = round(time.perf_counter() - mulai, 2)
                job.status = "done"
                return

            hasil = self.upscaler.upscale(job.img, job.model)
            self.storage.simpan(job.id, "ai", hasil)

            if job.compare:
                self.storage.simpan(job.id, "bicubic", bicubic(job.img, SCALE))

            job.output_height, job.output_width = hasil.shape[:2]
            job.duration_seconds = round(time.perf_counter() - mulai, 2)
            job.status = "done"
        except Exception:
            log.exception("Job %s gagal", job.id)
            job.error = "Pemrosesan gagal."
            job.status = "failed"
        finally:
            job.img = None
            job.selesai_pada = time.time()

    def _pembersih(self):
        while not self._stop.wait(self.interval_bersih):
            self.bersihkan()

    def bersihkan(self, sekarang=None):
        """Hapus job yang sudah selesai lebih lama dari TTL. Mengembalikan jumlahnya."""
        sekarang = time.time() if sekarang is None else sekarang
        with self._lock:
            kedaluwarsa = [
                j.id for j in self._jobs.values()
                if j.selesai_pada is not None
                and sekarang - j.selesai_pada > self.settings.ttl_seconds
            ]
            for job_id in kedaluwarsa:
                del self._jobs[job_id]
        for job_id in kedaluwarsa:
            self.storage.hapus(job_id)
        return len(kedaluwarsa)
