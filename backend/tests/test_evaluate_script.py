import importlib.util
from pathlib import Path

import cv2
import numpy as np
import pytest

_spec = importlib.util.spec_from_file_location(
    "evaluate_script", Path(__file__).resolve().parents[1] / "scripts" / "evaluate.py"
)
ev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ev)


def _nearest(lr):
    return cv2.resize(lr, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)


def _baca(path):
    img = cv2.imread(str(path))
    if img is None:
        raise ValueError("tidak bisa dibaca")
    return img


@pytest.fixture
def folder(tmp_path):
    rng = np.random.default_rng(0)
    for nama, (h, w) in {"b.png": (64, 64), "a.png": (64, 96), "besar.png": (256, 256)}.items():
        cv2.imwrite(str(tmp_path / nama), rng.integers(0, 256, (h, w, 3), dtype=np.uint8))
    (tmp_path / "rusak.png").write_text("bukan gambar")
    (tmp_path / "catatan.txt").write_text("diabaikan")
    return tmp_path


def test_urutan_dilewati_dan_ekstensi(folder, monkeypatch):
    asli = Path.iterdir
    monkeypatch.setattr(Path, "iterdir", lambda self: iter(sorted(asli(self), reverse=True)))
    baris, dilewati = ev.jalankan(folder, {"ai_foto": _nearest}, _baca, maks_lr=32)
    assert [b["gambar"] for b in baris] == ["a.png", "b.png"]
    assert sorted(n for n, _ in dilewati) == ["besar.png", "rusak.png"]


def test_rata_rata_benar(folder):
    baris, _ = ev.jalankan(folder, {"ai_foto": _nearest}, _baca, maks_lr=32)
    r = ev.rata_rata(baris)
    for m in ("bicubic", "ai_foto"):
        for k in ev.METRIK:
            assert r[m][k] == pytest.approx(np.mean([b["hasil"][m][k] for b in baris]))


def test_markdown_struktur(folder):
    baris, dilewati = ev.jalankan(folder, {"ai_foto": _nearest}, _baca, maks_lr=32)
    md = ev.buat_markdown(baris, dilewati, {"Device": "cpu"})
    assert "- Device: cpu" in md and "### a.png (HR 96x64, LR 24x16)" in md
    assert "## Rata-rata (2 gambar)" in md and "## Dilewati" in md
    assert "| Real-ESRGAN foto |" in md and "- besar.png:" in md
    assert md.count("| Bicubic |") == 3  # 2 gambar + rata-rata


def test_inf_ditulis_tanda_tak_hingga_dan_format_angka():
    h = {"psnr": float("inf"), "ssim": 1.0, "psnr_y": 30.12345, "ssim_y": 0.98765}
    baris = [{"gambar": "x.png", "ukuran_hr": (8, 8), "ukuran_lr": (2, 2), "hasil": {"bicubic": h}}]
    md = ev.buat_markdown(baris, [], {})
    assert "| Bicubic | ∞ | 1.0000 | 30.12 | 0.9877 |" in md


def test_tanpa_gambar_ditolak(tmp_path):
    with pytest.raises(ValueError, match="tidak ada gambar"):
        ev.buat_markdown([], [], {})
