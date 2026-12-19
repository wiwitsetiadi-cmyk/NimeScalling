"""Tes REST API dengan MockUpscaler. Endpoint, validasi, antrean, dan storage memakai kode asli."""
import time
from dataclasses import replace
from io import BytesIO

import pytest
from PIL import Image

from tests.helpers import gambar_derau


# ---- fixture dan helper ----
@pytest.fixture
def test_settings(test_settings):
    """Batas diperkecil agar tes 413 dan 429 murah."""
    return replace(test_settings, max_upload_mb=1, max_queue=2)


def kirim(client, data, nama="gambar.png", tipe="image/png", **form):
    return client.post("/api/jobs", files={"file": (nama, data, tipe)}, data=form)


def tunggu_status(client, job_id, status, timeout=5):
    """Polling status job sampai sesuai, atau gagalkan tes dengan pesan jelas."""
    batas = time.monotonic() + timeout
    terakhir = None
    while time.monotonic() < batas:
        terakhir = client.get(f"/api/jobs/{job_id}").json()["status"]
        if terakhir == status:
            return client.get(f"/api/jobs/{job_id}").json()
        time.sleep(0.02)
    pytest.fail(f"Job {job_id} tidak mencapai '{status}' dalam {timeout} detik (terakhir: '{terakhir}').")


# ---- A. pembuatan job ----
def test_upload_valid_202_dengan_id_dan_default(client, mock_upscaler, sample_image):
    mock_upscaler.tahan()
    r = kirim(client, sample_image)

    assert r.status_code == 202
    body = r.json()
    assert body["id"]
    assert body["status"] in ("queued", "processing")
    assert body["model"] == "foto"
    assert body["compare"] is True
    assert (body["input_width"], body["input_height"]) == (16, 12)


@pytest.mark.parametrize("model", ["foto", "anime"])
def test_model_dipilih_diteruskan_ke_upscaler(client, mock_upscaler, sample_image, model):
    job_id = kirim(client, sample_image, model=model).json()["id"]
    tunggu_status(client, job_id, "done")
    assert mock_upscaler.jenis_diproses == [model]


@pytest.mark.parametrize("nama,tipe,fixture", [
    ("a.png", "image/png", "sample_image"),
    ("a.jpg", "image/jpeg", "sample_jpeg"),
    ("a.webp", "image/webp", "sample_webp"),
])
def test_tiga_format_valid_diterima(client, request, nama, tipe, fixture):
    data = request.getfixturevalue(fixture)
    assert kirim(client, data, nama=nama, tipe=tipe).status_code == 202


# ---- B. status job ----
def test_job_berstatus_processing_saat_inferensi_berjalan(client, mock_upscaler, sample_image):
    mock_upscaler.tahan()
    job_id = kirim(client, sample_image).json()["id"]
    assert mock_upscaler.mulai.wait(5), "Worker tidak mulai memproses."

    assert client.get(f"/api/jobs/{job_id}").json()["status"] == "processing"

    mock_upscaler.lepas()
    tunggu_status(client, job_id, "done")


def test_job_selesai_membawa_metadata_ukuran_4x(client, mock_upscaler, sample_image):
    job_id = kirim(client, sample_image).json()["id"]
    body = tunggu_status(client, job_id, "done")

    assert (body["output_width"], body["output_height"]) == (64, 48)
    assert body["duration_seconds"] is not None
    assert body["error"] is None


def test_job_gagal_berstatus_failed_dengan_pesan(client, mock_upscaler, sample_image):
    mock_upscaler.fail = True
    job_id = kirim(client, sample_image).json()["id"]
    body = tunggu_status(client, job_id, "failed")

    assert body["error"] == "Pemrosesan gagal."
    assert body["output_width"] is None


# ---- C dan D. hasil dan compare ----
@pytest.mark.parametrize("variant", ["ai", "bicubic"])
def test_hasil_adalah_png_valid_berukuran_4x(client, mock_upscaler, sample_image, variant):
    job_id = kirim(client, sample_image).json()["id"]
    tunggu_status(client, job_id, "done")

    r = client.get(f"/api/jobs/{job_id}/result", params={"variant": variant})
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    with Image.open(BytesIO(r.content)) as pil:
        assert pil.format == "PNG"
        assert pil.size == (64, 48)


def test_varian_ai_dan_bicubic_adalah_dua_hasil_berbeda(client, mock_upscaler):
    job_id = kirim(client, gambar_derau()).json()["id"]
    tunggu_status(client, job_id, "done")

    ai = client.get(f"/api/jobs/{job_id}/result", params={"variant": "ai"}).content
    bicubic = client.get(f"/api/jobs/{job_id}/result", params={"variant": "bicubic"}).content
    assert ai != bicubic


def test_compare_false_hanya_membuat_varian_ai(client, mock_upscaler, sample_image):
    job_id = kirim(client, sample_image, compare="false").json()["id"]
    tunggu_status(client, job_id, "done")

    assert client.get(f"/api/jobs/{job_id}/result", params={"variant": "ai"}).status_code == 200
    assert client.get(f"/api/jobs/{job_id}/result", params={"variant": "bicubic"}).status_code == 404


def test_variant_tidak_valid_422(client, mock_upscaler, sample_image):
    job_id = kirim(client, sample_image).json()["id"]
    tunggu_status(client, job_id, "done")
    assert client.get(f"/api/jobs/{job_id}/result", params={"variant": "x"}).status_code == 422


# ---- E. penanganan kesalahan ----
def test_hasil_sebelum_selesai_409(client, mock_upscaler, sample_image):
    mock_upscaler.tahan()
    job_id = kirim(client, sample_image).json()["id"]
    assert client.get(f"/api/jobs/{job_id}/result").status_code == 409


def test_hasil_job_gagal_409(client, mock_upscaler, sample_image):
    mock_upscaler.fail = True
    job_id = kirim(client, sample_image).json()["id"]
    tunggu_status(client, job_id, "failed")
    assert client.get(f"/api/jobs/{job_id}/result").status_code == 409


def test_job_tidak_ada_404(client):
    assert client.get("/api/jobs/tidak-ada").status_code == 404
    assert client.get("/api/jobs/tidak-ada/result").status_code == 404


def test_model_tidak_valid_422(client, sample_image):
    assert kirim(client, sample_image, model="raksasa").status_code == 422


def test_antrean_penuh_429(client, mock_upscaler, sample_image):
    mock_upscaler.tahan()
    kirim(client, sample_image)                      # diambil worker, tertahan di gerbang
    assert mock_upscaler.mulai.wait(5)

    assert kirim(client, sample_image).status_code == 202   # antrean 1 dari 2
    assert kirim(client, sample_image).status_code == 202   # antrean 2 dari 2
    assert client.get("/api/health").json()["queue_length"] == 2

    assert kirim(client, sample_image).status_code == 429   # penuh


@pytest.mark.parametrize("ukuran", [1024 * 1024 + 1, 3 * 1024 * 1024])
def test_file_melebihi_batas_upload_413(client, ukuran):
    """Ukuran kecil lolos pengecekan header lalu kena batas baca. Ukuran besar kena header."""
    assert kirim(client, b"x" * ukuran).status_code == 413


# ---- validasi lewat API: yang diputuskan isi file, bukan nama ----
def test_teks_bernama_jpg_ditolak_415(client):
    r = kirim(client, b"ini hanya teks biasa" * 20, nama="gambar.jpg", tipe="image/jpeg")
    assert r.status_code == 415


def test_gambar_valid_bernama_salah_tetap_diterima(client, sample_jpeg):
    r = kirim(client, sample_jpeg, nama="foto.png", tipe="image/png")
    assert r.status_code == 202


def test_file_kosong_400(client):
    assert kirim(client, b"").status_code == 400


def test_dimensi_melebihi_batas_422(client):
    r = kirim(client, gambar_derau(ukuran=(513, 10)))
    assert r.status_code == 422
