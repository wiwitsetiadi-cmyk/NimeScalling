"""Tes JobManager: antrean, worker tunggal, penanganan job, dan TTL.

JobManager dan Storage memakai kode asli. Hanya Upscaler yang dipalsukan.
Waktu TTL dikendalikan lewat argumen `bersihkan(sekarang=...)`, tanpa menunggu.
"""
import time
from dataclasses import replace

import numpy as np
import pytest

from app.jobs import AntreanPenuh, JobManager
from app.storage import Storage
from tests.fakes import MockUpscaler


# ---- fixture dan helper ----
@pytest.fixture
def test_settings(test_settings):
    return replace(test_settings, max_queue=2)


@pytest.fixture
def upscaler(test_settings):
    return MockUpscaler(test_settings)


@pytest.fixture
def buat_manager(upscaler, test_settings, test_temp_dir):
    dibuat = []

    def _buat(settings=test_settings, interval_bersih=60.0):
        m = JobManager(upscaler, Storage(test_temp_dir), settings,
                       interval_bersih=interval_bersih)
        m.start()
        dibuat.append(m)
        return m

    yield _buat
    upscaler.lepas()  # worker yang tertahan harus bebas sebelum stop()
    for m in dibuat:
        m.stop()


@pytest.fixture
def manager(buat_manager):
    return buat_manager()


def gambar(lebar=16, tinggi=12):
    return np.zeros((tinggi, lebar, 3), dtype=np.uint8)


def tunggu(manager, job_id, status, timeout=5):
    batas = time.monotonic() + timeout
    while time.monotonic() < batas:
        job = manager.get(job_id)
        if job is not None and job.status == status:
            return job
        time.sleep(0.02)
    pytest.fail(f"Job {job_id} tidak mencapai '{status}' dalam {timeout} detik.")


def ada_file(manager, job_id, nama):
    return manager.storage.path(job_id, nama).is_file()


# ---- A. antrean ----
def test_job_diproses_sesuai_urutan_masuk(manager, upscaler):
    upscaler.tahan()
    a = manager.submit(gambar(10, 10), "foto", True)
    assert upscaler.mulai.wait(5)
    b = manager.submit(gambar(20, 10), "foto", True)
    c = manager.submit(gambar(30, 10), "anime", True)

    upscaler.lepas()
    for job in (a, b, c):
        tunggu(manager, job.id, "done")

    assert upscaler.panggilan == [
        ("foto", (10, 10)), ("foto", (10, 20)), ("anime", (10, 30)),
    ]


def test_worker_tunggal_tidak_menjalankan_dua_inferensi_bersamaan(manager, upscaler):
    upscaler.tahan()
    jobs = [manager.submit(gambar(), "foto", False)]
    assert upscaler.mulai.wait(5)  # tunggu worker mengambilnya, agar antrean kosong lagi
    jobs += [manager.submit(gambar(), "foto", False) for _ in range(2)]

    # Dua job menunggu di antrean, tetapi hanya satu yang boleh berjalan
    assert manager.panjang_antrean == 2
    assert upscaler.aktif == 1

    upscaler.lepas()
    for job in jobs:
        tunggu(manager, job.id, "done")
    assert upscaler.maks_aktif == 1


def test_antrean_penuh_melempar_dan_tidak_menyisakan_job(manager, upscaler):
    upscaler.tahan()
    manager.submit(gambar(), "foto", True)
    assert upscaler.mulai.wait(5)
    manager.submit(gambar(), "foto", True)
    manager.submit(gambar(), "foto", True)
    assert manager.panjang_antrean == 2

    sebelum = len(manager._jobs)  # akses privat disengaja: job yang ditolak tidak boleh bocor
    with pytest.raises(AntreanPenuh):
        manager.submit(gambar(), "foto", True)

    assert manager.panjang_antrean == 2
    assert len(manager._jobs) == sebelum


# ---- B. penanganan job ----
def test_job_berhasil_done_dan_membuang_gambar_input(manager):
    job = manager.submit(gambar(16, 12), "foto", True)
    tunggu(manager, job.id, "done")

    assert (job.output_width, job.output_height) == (64, 48)
    assert job.duration_seconds is not None
    assert job.error is None
    assert job.selesai_pada is not None
    assert job.img is None  # input dibuang agar memori tidak menumpuk


def test_job_gagal_failed_tanpa_file_hasil(manager, upscaler):
    upscaler.fail = True
    job = manager.submit(gambar(), "foto", True)
    tunggu(manager, job.id, "failed")

    assert job.error == "Pemrosesan gagal."
    assert job.img is None
    assert job.selesai_pada is not None
    assert not ada_file(manager, job.id, "ai")
    assert not ada_file(manager, job.id, "bicubic")


def test_worker_tetap_hidup_setelah_job_gagal(manager, upscaler):
    upscaler.fail = True
    gagal = manager.submit(gambar(), "foto", True)
    tunggu(manager, gagal.id, "failed")

    upscaler.fail = False
    berikutnya = manager.submit(gambar(), "foto", True)
    tunggu(manager, berikutnya.id, "done")


def test_compare_true_menyimpan_dua_varian(manager):
    job = manager.submit(gambar(), "foto", True)
    tunggu(manager, job.id, "done")
    assert ada_file(manager, job.id, "ai")
    assert ada_file(manager, job.id, "bicubic")


def test_compare_false_hanya_menyimpan_varian_ai(manager):
    job = manager.submit(gambar(), "foto", False)
    tunggu(manager, job.id, "done")
    assert ada_file(manager, job.id, "ai")
    assert not ada_file(manager, job.id, "bicubic")


# ---- C. TTL ----
def test_job_belum_kedaluwarsa_tetap_ada(manager, test_settings):
    job = manager.submit(gambar(), "foto", True)
    tunggu(manager, job.id, "done")

    # Tepat di batas TTL belum dihapus (aturannya "lebih lama dari TTL")
    assert manager.bersihkan(sekarang=job.selesai_pada + test_settings.ttl_seconds) == 0
    assert manager.get(job.id) is not None
    assert ada_file(manager, job.id, "ai")


def test_job_kedaluwarsa_dihapus_beserta_filenya(manager, test_settings):
    job = manager.submit(gambar(), "foto", True)
    tunggu(manager, job.id, "done")
    folder_job = manager.storage.path(job.id, "ai").parent
    assert folder_job.is_dir()

    jumlah = manager.bersihkan(sekarang=job.selesai_pada + test_settings.ttl_seconds + 1)

    assert jumlah == 1
    assert manager.get(job.id) is None
    assert not folder_job.exists()


def test_job_gagal_yang_kedaluwarsa_juga_dibersihkan(manager, upscaler, test_settings):
    upscaler.fail = True
    job = manager.submit(gambar(), "foto", True)
    tunggu(manager, job.id, "failed")

    assert manager.bersihkan(sekarang=job.selesai_pada + test_settings.ttl_seconds + 1) == 1
    assert manager.get(job.id) is None


def test_job_yang_belum_selesai_tidak_pernah_dihapus(manager, upscaler):
    upscaler.tahan()
    berjalan = manager.submit(gambar(), "foto", True)
    assert upscaler.mulai.wait(5)
    antre = manager.submit(gambar(), "foto", True)

    assert manager.bersihkan(sekarang=time.time() + 10**9) == 0
    assert manager.get(berjalan.id) is not None
    assert manager.get(antre.id) is not None


def test_hanya_job_kedaluwarsa_yang_dihapus(manager, upscaler, test_settings):
    lama = manager.submit(gambar(), "foto", True)
    tunggu(manager, lama.id, "done")
    lama.selesai_pada -= test_settings.ttl_seconds + 10  # dibuat tampak lama

    baru = manager.submit(gambar(), "foto", True)
    tunggu(manager, baru.id, "done")

    assert manager.bersihkan() == 1
    assert manager.get(lama.id) is None
    assert manager.get(baru.id) is not None
    assert ada_file(manager, baru.id, "ai")


def test_semua_kedaluwarsa_tidak_menyisakan_file_sementara(manager, test_settings):
    jobs = [manager.submit(gambar(), "foto", True) for _ in range(2)]
    for job in jobs:
        tunggu(manager, job.id, "done")

    manager.bersihkan(sekarang=time.time() + test_settings.ttl_seconds + 1)
    assert list(manager.storage.folder.iterdir()) == []


def test_pembersih_latar_menghapus_job_otomatis(buat_manager, test_settings):
    manager = buat_manager(settings=replace(test_settings, ttl_seconds=0),
                           interval_bersih=0.05)
    job = manager.submit(gambar(), "foto", True)
    tunggu(manager, job.id, "done")

    batas = time.monotonic() + 5
    while manager.get(job.id) is not None and time.monotonic() < batas:
        time.sleep(0.02)
    assert manager.get(job.id) is None


def test_job_kedaluwarsa_tidak_dapat_diakses_lewat_api(client, mock_upscaler,
                                                      sample_image, test_settings):
    manager = client.app.state.manager
    job_id = client.post("/api/jobs", files={"file": ("a.png", sample_image, "image/png")}).json()["id"]
    tunggu(manager, job_id, "done")
    selesai = manager.get(job_id).selesai_pada

    manager.bersihkan(sekarang=selesai + test_settings.ttl_seconds + 1)

    assert client.get(f"/api/jobs/{job_id}").status_code == 404
    assert client.get(f"/api/jobs/{job_id}/result").status_code == 404
