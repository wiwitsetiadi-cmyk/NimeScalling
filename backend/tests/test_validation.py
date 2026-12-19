"""Tes validasi_gambar: keputusan diambil dari isi file, bukan ekstensi atau header.

Kode status: 400 file rusak, 415 bukan gambar yang didukung, 422 dimensi melebihi batas.
Batas ukuran upload (413) ada di endpoint, jadi diuji di test_api.py.
"""
from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from app.validation import ValidasiGagal, validasi_gambar
from tests.helpers import gambar_derau


def kode_gagal(data, settings):
    with pytest.raises(ValidasiGagal) as info:
        validasi_gambar(data, settings)
    return info.value.status_code


# ---- gambar valid ----
def test_png_valid_lolos_sebagai_bgr_uint8(sample_image, test_settings):
    img = validasi_gambar(sample_image, test_settings)
    assert isinstance(img, np.ndarray)
    assert img.dtype == np.uint8
    assert img.shape == (12, 16, 3)


def test_jpeg_valid_lolos(sample_jpeg, test_settings):
    assert validasi_gambar(sample_jpeg, test_settings).shape == (12, 16, 3)


def test_webp_valid_lolos(sample_webp, test_settings):
    assert validasi_gambar(sample_webp, test_settings).shape == (12, 16, 3)


def test_png_transparan_lolos_sebagai_bgra(test_settings):
    img = validasi_gambar(gambar_derau("PNG", mode="RGBA"), test_settings)
    assert img.shape == (12, 16, 4)


# ---- 400: file rusak ----
def test_file_kosong_400(test_settings):
    assert kode_gagal(b"", test_settings) == 400


@pytest.mark.parametrize("format_", ["PNG", "JPEG", "WEBP"])
def test_gambar_terpotong_di_tengah_data_400(test_settings, format_):
    """Header benar, isi terpotong: lolos pengecekan header, gagal saat decode penuh."""
    data = gambar_derau(format_, ukuran=(64, 64))
    assert kode_gagal(data[: len(data) // 2], test_settings) == 400


# ---- 415: bukan gambar yang didukung ----
def test_teks_berpura_pura_gambar_415(test_settings):
    assert kode_gagal(b"ini bukan gambar, hanya teks biasa" * 10, test_settings) == 415


def test_png_terpotong_sebelum_header_selesai_415(test_settings):
    """Perilaku tercatat: signature PNG ada tetapi header tidak lengkap, Pillow
    melaporkannya sebagai 'tidak dikenali', jadi 415 dan bukan 400.
    Potongan di tengah data piksel (tes di atas) tetap 400."""
    data = gambar_derau("PNG", ukuran=(64, 64))
    assert kode_gagal(data[:12], test_settings) == 415


@pytest.mark.parametrize("format_", ["GIF", "BMP"])
def test_format_tidak_didukung_415(test_settings, format_):
    buffer = BytesIO()
    Image.new("RGB", (8, 8)).save(buffer, format=format_)
    assert kode_gagal(buffer.getvalue(), test_settings) == 415


# ---- 422: dimensi melebihi batas ----
def test_lebar_melebihi_batas_422(test_settings):
    data = gambar_derau("PNG", ukuran=(test_settings.max_input_side + 1, 10))
    assert kode_gagal(data, test_settings) == 422


def test_tinggi_melebihi_batas_422(test_settings):
    data = gambar_derau("PNG", ukuran=(10, test_settings.max_input_side + 1))
    assert kode_gagal(data, test_settings) == 422


def test_tepat_di_batas_diterima(test_settings):
    data = gambar_derau("PNG", ukuran=(test_settings.max_input_side, 10))
    assert validasi_gambar(data, test_settings).shape[:2] == (10, test_settings.max_input_side)
