import importlib.util
from pathlib import Path

import cv2
import numpy as np
import pytest

_spec = importlib.util.spec_from_file_location(
    "crop_script", Path(__file__).resolve().parents[1] / "scripts" / "crop_compare.py"
)
cc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cc)


def _nearest(lr):
    return cv2.resize(lr, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)


def _hr_posisi(h=64, w=96):
    """Piksel menyandikan posisinya: B = x, G = y, R = 7 (nilai < 256)."""
    gambar = np.zeros((h, w, 3), np.uint8)
    gambar[..., 0] = np.arange(w)[None, :]
    gambar[..., 1] = np.arange(h)[:, None]
    gambar[..., 2] = 7
    return gambar


def _panel(kanvas, i, w, h, zoom):
    arr = np.asarray(kanvas)
    x0 = i * (w * zoom + cc.GAP)
    return arr[cc.LABEL_H:cc.LABEL_H + h * zoom, x0:x0 + w * zoom]


def test_ukuran_kanvas_dan_jumlah_panel():
    k = cc.buat_perbandingan(_hr_posisi(), (10, 20, 16, 8), {"ai_foto": _nearest, "ai_anime": _nearest}, zoom=3)
    assert k.size == (4 * 48 + 3 * cc.GAP, cc.LABEL_H + 24)


def test_koordinat_crop_tepat_xy_tidak_tertukar():
    hr = _hr_posisi()
    k = cc.buat_perbandingan(hr, (10, 20, 16, 8), {}, zoom=1)
    asli = _panel(k, 0, 16, 8, 1)  # kanvas RGB: (R, G, B) = (7, y, x)
    assert asli.shape == (8, 16, 3)
    assert tuple(asli[0, 0]) == (7, 20, 10)   # kiri-atas = (x=10, y=20)
    assert tuple(asli[7, 15]) == (7, 27, 25)  # kanan-bawah = (x=25, y=27)


def test_zoom_memakai_nearest_piksel_utuh():
    hr = np.random.default_rng(0).integers(0, 256, (64, 64, 3), dtype=np.uint8)
    k = cc.buat_perbandingan(hr, (8, 12, 6, 5), {}, zoom=5)
    rgb = cv2.cvtColor(hr[12:17, 8:14], cv2.COLOR_BGR2RGB)
    harapan = np.repeat(np.repeat(rgb, 5, axis=0), 5, axis=1)  # tiap piksel jadi blok 5x5
    assert (_panel(k, 0, 6, 5, 5) == harapan).all()


def test_panel_metode_diambil_dari_area_yang_sama():
    hr = _hr_posisi()
    k = cc.buat_perbandingan(hr, (10, 20, 16, 8), {"oracle": lambda lr: hr}, zoom=2)
    # metode sempurna harus identik dengan panel Asli, dan urutan: Asli, Bicubic, oracle
    assert (_panel(k, 2, 16, 8, 2) == _panel(k, 0, 16, 8, 2)).all()
    assert not (_panel(k, 1, 16, 8, 2) == _panel(k, 0, 16, 8, 2)).all()  # bicubic != asli


def test_label_digambar():
    k = np.asarray(cc.buat_perbandingan(_hr_posisi(), (0, 0, 40, 8), {}, zoom=4))
    strip = k[:cc.LABEL_H, :40 * 4]
    assert (strip != np.array(cc.LATAR)).any()  # ada piksel teks di atas panel pertama


def test_crop_di_luar_gambar_ditolak_sebelum_inferensi():
    panggilan = []
    metode = {"ai_foto": lambda lr: panggilan.append(1) or _nearest(lr)}
    for crop in [(90, 0, 16, 8), (0, 60, 16, 8), (-1, 0, 4, 4), (0, 0, 0, 4), (0, 0, 4, 0)]:
        with pytest.raises(ValueError, match="di luar gambar"):
            cc.buat_perbandingan(_hr_posisi(), crop, metode)
    assert panggilan == []


def test_batas_memakai_ukuran_setelah_dipotong_kelipatan_4():
    hr = _hr_posisi(66, 66)  # dipotong menjadi 64x64
    cc.buat_perbandingan(hr, (60, 60, 4, 4), {}, zoom=1)  # tepat di batas: diterima
    with pytest.raises(ValueError, match="di luar gambar"):
        cc.buat_perbandingan(hr, (60, 60, 5, 5), {}, zoom=1)


def test_keluaran_metode_berukuran_salah_ditolak():
    with pytest.raises(ValueError, match="ukuran"):
        cc.buat_perbandingan(_hr_posisi(), (0, 0, 8, 8), {"rusak": lambda lr: lr})


def test_zoom_otomatis():
    assert cc.zoom_otomatis(64, 64) == 4
    assert cc.zoom_otomatis(80, 40) == 3
    assert cc.zoom_otomatis(400, 400) == 1
