import json
import time
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from app.jobs import AntreanPenuh, JobManager


class FakeUpscaler:
    def __init__(self, gagal=False, kembalikan=None):
        self.gagal, self.kembalikan, self.panggilan = gagal, kembalikan, []

    def upscale(self, img, jenis):
        self.panggilan.append((jenis, img.shape[:2]))
        if self.gagal:
            raise RuntimeError("model rusak")
        if self.kembalikan is not None:
            return self.kembalikan
        return cv2.resize(img, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)


class FakeStorage:
    def __init__(self):
        self.dihapus = []

    def hapus(self, job_id):
        self.dihapus.append(job_id)


def _hr(h=64, w=64):
    return np.random.default_rng(0).integers(0, 256, (h, w, 3), dtype=np.uint8)


def _manager(upscaler, max_queue=3):
    return JobManager(upscaler, FakeStorage(), SimpleNamespace(max_queue=max_queue, ttl_seconds=10),
                      interval_bersih=3600)


def _tunggu(job, batas=5.0):
    akhir = time.time() + batas
    while job.status in ("queued", "processing") and time.time() < akhir:
        time.sleep(0.01)
    return job


@pytest.fixture
def jalan():
    dibuat = []

    def buat(*a, **k):
        m = _manager(*a, **k)
        m.start()
        dibuat.append(m)
        return m

    yield buat
    for m in dibuat:
        m.stop()


def test_evaluasi_selesai_dengan_hasil(jalan):
    up = FakeUpscaler()
    m = jalan(up)
    job = _tunggu(m.submit_evaluasi(_hr(), ("foto", "anime")))
    assert job.status == "done" and job.jenis == "evaluate"
    assert list(job.hasil_evaluasi["hasil"]) == ["bicubic", "ai_foto", "ai_anime"]
    assert job.img is None and job.duration_seconds is not None
    assert [p[0] for p in up.panggilan] == ["foto", "anime"]
    assert up.panggilan[0][1] == (16, 16)  # yang masuk ke model adalah LR, bukan HR


def test_hanya_model_dipilih(jalan):
    up = FakeUpscaler()
    job = _tunggu(jalan(up).submit_evaluasi(_hr(), ("anime",)))
    assert list(job.hasil_evaluasi["hasil"]) == ["bicubic", "ai_anime"]
    assert [p[0] for p in up.panggilan] == ["anime"]


def test_hasil_aman_json_saat_psnr_tak_hingga(jalan):
    hr = _hr()
    job = _tunggu(jalan(FakeUpscaler(kembalikan=hr)).submit_evaluasi(hr, ("foto",)))
    assert job.status == "done"
    assert job.hasil_evaluasi["hasil"]["ai_foto"]["psnr"] is None
    json.dumps(job.hasil_evaluasi, allow_nan=False)


def test_gagal_tetap_membuat_worker_hidup(jalan):
    up = FakeUpscaler(gagal=True)
    m = jalan(up)
    gagal = _tunggu(m.submit_evaluasi(_hr(), ("foto",)))
    assert gagal.status == "failed" and gagal.hasil_evaluasi is None and gagal.img is None
    up.gagal = False
    assert _tunggu(m.submit_evaluasi(_hr(), ("foto",))).status == "done"


def test_evaluasi_memakai_slot_antrean_yang_sama():
    m = _manager(FakeUpscaler(), max_queue=2)  # worker sengaja tidak dijalankan
    m.submit_evaluasi(_hr(), ("foto",))
    m.submit(_hr(), "foto", True)
    with pytest.raises(AntreanPenuh):
        m.submit_evaluasi(_hr(), ("foto",))
    assert len(m._jobs) == 2  # job yang ditolak tidak bocor


def test_job_evaluasi_kedaluwarsa_dihapus(jalan):
    m = jalan(FakeUpscaler())
    job = _tunggu(m.submit_evaluasi(_hr(), ("foto",)))
    assert m.bersihkan(sekarang=job.selesai_pada + 11) == 1
    assert m.get(job.id) is None and job.id in m.storage.dihapus


def test_submit_biasa_tetap_jenis_upscale():
    job = _manager(FakeUpscaler()).submit(_hr(), "foto", True)
    assert job.jenis == "upscale" and job.hasil_evaluasi is None
