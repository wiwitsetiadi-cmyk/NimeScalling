"""Tes endpoint /api/evaluate. Memakai fixture client dan mock_upscaler dari conftest."""
import time
from io import BytesIO

import numpy as np
from PIL import Image

from tests.conftest import buat_gambar_bytes


def _derau_png(ukuran=(64, 64), format_="PNG"):
    """Gambar acak (seed tetap) sebagai bytes; ukuran = (lebar, tinggi)."""
    arr = np.random.default_rng(0).integers(0, 256, (ukuran[1], ukuran[0], 3), dtype=np.uint8)
    buf = BytesIO()
    Image.fromarray(arr).save(buf, format=format_)
    return buf.getvalue()


def _kirim(client, data, nama="ref.png", **form):
    return client.post("/api/evaluate", files={"file": (nama, data)}, data=form)


def _tunggu(client, job_id, batas=5.0):
    akhir = time.time() + batas
    while time.time() < akhir:
        body = client.get(f"/api/evaluate/{job_id}").json()
        if body["status"] in ("done", "failed"):
            return body
        time.sleep(0.01)
    raise AssertionError("evaluasi tidak selesai tepat waktu")


def test_diterima_202_dengan_default_kedua_model(client, mock_upscaler):
    mock_upscaler.tahan()
    r = _kirim(client, _derau_png())
    assert r.status_code == 202
    body = r.json()
    assert body["status"] in ("queued", "processing")
    assert body["models"] == ["foto", "anime"]
    assert (body["input_width"], body["input_height"]) == (64, 64)
    assert body["result"] is None
    mock_upscaler.lepas()


def test_selesai_dengan_metrik_dan_ukuran(client, mock_upscaler):
    body = _tunggu(client, _kirim(client, _derau_png((64, 48))).json()["id"])
    assert body["status"] == "done" and body["duration_seconds"] is not None
    hasil = body["result"]
    assert (hasil["hr_width"], hasil["hr_height"]) == (64, 48)
    assert (hasil["lr_width"], hasil["lr_height"]) == (16, 12)
    assert list(hasil["metrics"]) == ["bicubic", "ai_foto", "ai_anime"]
    assert set(hasil["metrics"]["ai_foto"]) == {"psnr", "ssim", "psnr_y", "ssim_y"}
    assert mock_upscaler.panggilan == [("foto", (12, 16)), ("anime", (12, 16))]


def test_satu_model_saja(client, mock_upscaler):
    body = _tunggu(client, _kirim(client, _derau_png(), model="anime").json()["id"])
    assert body["models"] == ["anime"]
    assert list(body["result"]["metrics"]) == ["bicubic", "ai_anime"]
    assert mock_upscaler.jenis_diproses == ["anime"]


def test_sisi_dipotong_ke_kelipatan_4(client):
    body = _tunggu(client, _kirim(client, _derau_png((103, 66))).json()["id"])
    assert (body["result"]["hr_width"], body["result"]["hr_height"]) == (100, 64)
    assert body["input_width"] == 103  # ukuran upload asli tetap dilaporkan


def test_gambar_identik_psnr_null_dan_respons_tetap_valid(client):
    # gambar satu warna: perkecil lalu besarkan nearest memberi hasil identik
    body = _tunggu(client, _kirim(client, buat_gambar_bytes("PNG", (32, 32))).json()["id"])
    metrik = body["result"]["metrics"]["ai_foto"]
    assert metrik["psnr"] is None and metrik["psnr_y"] is None
    assert metrik["ssim"] == 1.0


def test_job_gagal(client, mock_upscaler):
    mock_upscaler.fail = True
    body = _tunggu(client, _kirim(client, _derau_png()).json()["id"])
    assert body["status"] == "failed" and body["error"] and body["result"] is None


def test_batas_referensi_empat_kali_batas_input(client):
    # max_input_side=512 di test_settings -> referensi boleh sampai 2048
    assert _kirim(client, _derau_png((2048, 8))).status_code == 202
    r = _kirim(client, _derau_png((2049, 8)))
    assert r.status_code == 422 and "2048" in r.json()["detail"]


def test_sisi_terpendek_minimal_8(client):
    assert _kirim(client, _derau_png((8, 8))).status_code == 202
    assert _kirim(client, _derau_png((7, 64))).status_code == 422


def test_validasi_isi_file(client):
    assert _kirim(client, b"").status_code == 400
    assert _kirim(client, b"bukan gambar", nama="x.png").status_code == 415
    assert _kirim(client, _derau_png(format_="GIF")).status_code == 415


def test_file_terlalu_besar_413(client):
    r = _kirim(client, b"x" * (10 * 1024 * 1024 + 1))
    assert r.status_code == 413


def test_model_tidak_valid_422(client):
    assert _kirim(client, _derau_png(), model="lain").status_code == 422


def test_antrean_penuh_429_dan_berbagi_dengan_job_biasa(client, mock_upscaler, sample_image):
    mock_upscaler.tahan()
    client.post("/api/jobs", files={"file": ("a.png", sample_image)})
    assert mock_upscaler.mulai.wait(5)  # job pertama diambil worker, antrean kosong lagi
    kode = [_kirim(client, _derau_png()).status_code for _ in range(5)]  # max_queue = 5
    assert kode == [202] * 5
    assert _kirim(client, _derau_png()).status_code == 429
    assert client.post("/api/jobs", files={"file": ("b.png", sample_image)}).status_code == 429
    mock_upscaler.lepas()


def test_id_tidak_dikenal_404(client):
    assert client.get("/api/evaluate/tidak-ada").status_code == 404


def test_endpoint_job_biasa_menolak_job_evaluasi(client):
    eval_id = _kirim(client, _derau_png()).json()["id"]
    _tunggu(client, eval_id)
    assert client.get(f"/api/jobs/{eval_id}").status_code == 404
    assert client.get(f"/api/jobs/{eval_id}/result").status_code == 404


def test_endpoint_evaluasi_menolak_job_biasa(client, sample_image):
    job_id = client.post("/api/jobs", files={"file": ("a.png", sample_image)}).json()["id"]
    assert client.get(f"/api/evaluate/{job_id}").status_code == 404


def test_hasil_job_biasa_404_bukan_409_untuk_evaluasi_yang_belum_selesai(client, mock_upscaler):
    mock_upscaler.tahan()
    eval_id = _kirim(client, _derau_png()).json()["id"]
    assert client.get(f"/api/jobs/{eval_id}/result").status_code == 404
    mock_upscaler.lepas()
