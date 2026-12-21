import cv2
import numpy as np
import pytest

from app import evaluation


def _hr(h=64, w=64, seed=0):
    return np.random.default_rng(seed).integers(0, 256, (h, w, 3), dtype=np.uint8)


def _nearest(lr):
    return cv2.resize(lr, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)


def test_struktur_hasil_dan_ukuran():
    out = evaluation.evaluasi(_hr(64, 96), {"ai": _nearest})
    assert out["ukuran_hr"] == (64, 96) and out["ukuran_lr"] == (16, 24)
    assert list(out["hasil"]) == ["bicubic", "ai"]
    assert set(out["hasil"]["ai"]) == {"psnr", "ssim", "psnr_y", "ssim_y"}


def test_potong_ke_kelipatan_4():
    out = evaluation.evaluasi(_hr(66, 103), {"ai": _nearest})
    assert out["ukuran_hr"] == (64, 100) and out["ukuran_lr"] == (16, 25)


def test_alfa_dibuang():
    bgra = np.dstack([_hr(), np.zeros((64, 64), np.uint8)])
    assert evaluation.siapkan_referensi(bgra).shape == (64, 64, 3)


def test_metode_sempurna_memberi_inf_dan_ssim_1():
    hr = _hr()
    out = evaluation.evaluasi(hr, {"oracle": lambda lr: hr})
    assert out["hasil"]["oracle"]["psnr"] == float("inf")
    assert out["hasil"]["oracle"]["ssim"] == pytest.approx(1.0)


def test_urutan_bgr_benar_untuk_kanal_y():
    # Referensi merah murni (BGR 0,0,255), keluaran hijau murni (BGR 0,255,0).
    # Y merah = 81,48 -> 81 ; Y hijau = 144,55 -> 145 ; selisih 64.
    hr = np.zeros((32, 32, 3), np.uint8)
    hr[..., 2] = 255
    hijau = np.zeros((32, 32, 3), np.uint8)
    hijau[..., 1] = 255
    out = evaluation.evaluasi(hr, {"hijau": lambda lr: hijau})
    assert out["hasil"]["hijau"]["psnr_y"] == pytest.approx(10 * np.log10(255**2 / 64**2))


def test_perkecil_pakai_antialias():
    # garis periode 3 px (di atas Nyquist hasil 4x): tanpa antialias baris hasil
    # bergantian terang/gelap, dengan antialias nyaris rata
    garis = np.zeros((96, 96, 3), np.uint8)
    garis[::3] = 255
    assert evaluation.perkecil(garis)[..., 0].mean(axis=1).std() < 15


def test_ukuran_keluaran_salah_ditolak():
    with pytest.raises(ValueError, match="ukuran"):
        evaluation.evaluasi(_hr(), {"rusak": lambda lr: lr})


def test_melebihi_batas_lr_ditolak_dan_tepat_batas_diterima():
    hr = _hr(64, 64)  # LR 16
    evaluation.evaluasi(hr, {}, maks_sisi_lr=16)
    with pytest.raises(ValueError, match="melebihi"):
        evaluation.evaluasi(hr, {}, maks_sisi_lr=15)


def test_terlalu_kecil_dan_nama_dicadangkan():
    with pytest.raises(ValueError, match="terlalu kecil"):
        evaluation.evaluasi(_hr(3, 3), {})
    with pytest.raises(ValueError, match="dicadangkan"):
        evaluation.evaluasi(_hr(), {"bicubic": _nearest})


def test_input_bukan_uint8_berwarna_ditolak():
    with pytest.raises(ValueError):
        evaluation.siapkan_referensi(_hr().astype(np.float32))
    with pytest.raises(ValueError):
        evaluation.siapkan_referensi(_hr()[..., 0])


def test_ke_json_inf_menjadi_none_dan_aman_dikirim():
    import json

    hr = _hr()
    out = evaluation.evaluasi(hr, {"oracle": lambda lr: hr})
    j = evaluation.ke_json(out)
    assert j["hasil"]["oracle"]["psnr"] is None
    assert j["hasil"]["oracle"]["ssim"] == pytest.approx(1.0)
    assert j["ukuran_hr"] == [64, 64]
    json.dumps(j, allow_nan=False)  # tidak boleh melempar
