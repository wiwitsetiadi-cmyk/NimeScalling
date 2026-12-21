"""Potong satu area dari gambar referensi, lalu susun berdampingan:
Asli (HR) | Bicubic | Real-ESRGAN foto | Real-ESRGAN anime.

Koordinat crop memakai piksel gambar asli (kiri-atas = 0,0), sama seperti di Paint.
Dari folder backend:
    python scripts/crop_compare.py dataset_uji/Elliot.jpg --crop 300 200 80 80
    python scripts/crop_compare.py dataset_uji/Elliot.jpg --crop 300 200 80 80 --zoom 4 --model foto
Pipeline sama dengan evaluate.py (perkecil 4x lalu besarkan), jadi hasilnya sejalan dengan tabel.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from app.bicubic import bicubic  # noqa: E402
from app.evaluation import perkecil, siapkan_referensi  # noqa: E402

GAP = 8
LABEL_H = 28
LATAR = (32, 32, 32)
LABEL = {"ai_foto": "Real-ESRGAN foto", "ai_anime": "Real-ESRGAN anime"}


def zoom_otomatis(lebar, tinggi, target=300):
    """Zoom bulat agar sisi terpanjang tiap panel mendekati `target` px (minimal 1)."""
    return max(1, target // max(lebar, tinggi))


def potong(img, x, y, w, h):
    tinggi, lebar = img.shape[:2]
    if w < 1 or h < 1 or x < 0 or y < 0 or x + w > lebar or y + h > tinggi:
        raise ValueError(
            f"crop (x={x}, y={y}, w={w}, h={h}) di luar gambar {lebar}x{tinggi} px"
        )
    return img[y:y + h, x:x + w]


def _font():
    try:
        return ImageFont.load_default(size=16)
    except TypeError:  # Pillow lama tanpa parameter size
        return ImageFont.load_default()


def susun(panel, zoom):
    """`panel`: daftar (label, array RGB uint8) berukuran sama. Mengembalikan gambar PIL."""
    besar = [cv2.resize(p, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
             for _, p in panel]
    tinggi_p, lebar_p = besar[0].shape[:2]
    n = len(panel)
    kanvas = Image.new("RGB", (n * lebar_p + (n - 1) * GAP, LABEL_H + tinggi_p), LATAR)
    tulis, font = ImageDraw.Draw(kanvas), _font()
    for i, ((label, _), gambar) in enumerate(zip(panel, besar)):
        x0 = i * (lebar_p + GAP)
        kanvas.paste(Image.fromarray(gambar), (x0, LABEL_H))
        tulis.text((x0 + 4, 6), label, fill=(255, 255, 255), font=font)
    return kanvas


def buat_perbandingan(hr, crop, metode, zoom=None):
    """`hr` BGR; `crop` = (x, y, w, h) dalam piksel gambar asli; `metode`: nama -> fungsi BGR->BGR."""
    hr = siapkan_referensi(hr)
    x, y, w, h = crop
    asli = potong(hr, x, y, w, h)  # divalidasi sebelum inferensi yang mahal
    lr = perkecil(hr)

    hasil = {"Bicubic": bicubic(lr)}
    for nama, fn in metode.items():
        hasil[LABEL.get(nama, nama)] = fn(lr)

    panel = [("Asli (HR)", cv2.cvtColor(asli, cv2.COLOR_BGR2RGB))]
    for label, keluar in hasil.items():
        if keluar.shape != hr.shape:
            raise ValueError(f"{label}: ukuran {keluar.shape} != referensi {hr.shape}")
        panel.append((label, cv2.cvtColor(potong(keluar, x, y, w, h), cv2.COLOR_BGR2RGB)))
    return susun(panel, zoom or zoom_otomatis(w, h))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("gambar")
    ap.add_argument("--crop", nargs=4, type=int, required=True, metavar=("X", "Y", "W", "H"))
    ap.add_argument("--zoom", type=int, default=None, help="default: otomatis (sisi panel ~300 px)")
    ap.add_argument("--model", nargs="+", choices=["foto", "anime"], default=["foto", "anime"])
    ap.add_argument("--keluar", default=None)
    a = ap.parse_args()

    # impor berat hanya di sini agar buat_perbandingan bisa diuji tanpa GPU
    from app.config import load_settings
    from app.upscaler import Upscaler, baca_gambar

    up = Upscaler(load_settings())
    metode = {f"ai_{j}": (lambda lr, j=j: up.upscale(lr, j)) for j in a.model}
    try:
        gambar = buat_perbandingan(baca_gambar(a.gambar), tuple(a.crop), metode, a.zoom)
    except ValueError as e:
        raise SystemExit(f"Gagal: {e}")

    x, y, _, _ = a.crop
    keluar = Path(a.keluar) if a.keluar else (
        Path(__file__).resolve().parents[2] / "docs" / "img" / f"{Path(a.gambar).stem}_x{x}_y{y}.png")
    keluar.parent.mkdir(parents=True, exist_ok=True)
    gambar.save(keluar, optimize=True)
    print(f"Disimpan: {keluar} ({gambar.width}x{gambar.height} px, {keluar.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
