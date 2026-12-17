"""Benchmark waktu dan VRAM: bicubic vs Real-ESRGAN, GPU vs CPU.

Pemakaian dari folder backend:
    python scripts/benchmark.py gambar1.jpg gambar2.png
    python scripts/benchmark.py gambar.jpg --device cuda --ulang 3
    python scripts/benchmark.py gambar.jpg --device cpu --ulang 1 --jenis foto

Output berupa tabel Markdown. Gambar yang lebih besar dari --sisi diperkecil
dulu (default: batas input aplikasi), supaya hasil mewakili pemakaian nyata.
"""
import argparse
import dataclasses
import sys
import time
from pathlib import Path

import cv2
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.bicubic import bicubic  # noqa: E402
from app.config import load_settings  # noqa: E402
from app.upscaler import MODEL_CONFIG, SCALE, Upscaler, baca_gambar  # noqa: E402

KOLOM = ["Gambar", "Input", "Hasil", "Metode", "Device", "Tile", "Half",
         "Waktu (detik)", "VRAM puncak (MB)"]


def perkecil(img, batas):
    tinggi, lebar = img.shape[:2]
    sisi = max(lebar, tinggi)
    if sisi <= batas:
        return img
    rasio = batas / sisi
    ukuran = (max(1, round(lebar * rasio)), max(1, round(tinggi * rasio)))
    return cv2.resize(img, ukuran, interpolation=cv2.INTER_AREA)


def rata_rata_waktu(fungsi, ulang):
    total = 0.0
    for _ in range(ulang):
        mulai = time.perf_counter()
        fungsi()
        total += time.perf_counter() - mulai
    return total / ulang


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("gambar", nargs="+", type=Path)
    p.add_argument("--device", nargs="+", choices=["cuda", "cpu"],
                   help="default: semua yang tersedia")
    p.add_argument("--jenis", nargs="+", choices=list(MODEL_CONFIG),
                   default=list(MODEL_CONFIG))
    p.add_argument("--sisi", type=int, help="batas sisi terpanjang input (px)")
    p.add_argument("--ulang", type=int, default=3, help="jumlah pengukuran per kombinasi")
    p.add_argument("--simpan", type=Path, help="simpan tabel ke file ini")
    args = p.parse_args()

    settings = load_settings()
    sisi = args.sisi or settings.max_input_side
    tersedia = ["cuda", "cpu"] if torch.cuda.is_available() else ["cpu"]
    daftar_device = args.device or tersedia
    if "cuda" in daftar_device and "cuda" not in tersedia:
        raise SystemExit("--device cuda diminta, tetapi GPU CUDA tidak tersedia.")

    gambar = [(path.name, perkecil(baca_gambar(path), sisi)) for path in args.gambar]

    baris = []

    for nama, img in gambar:
        tinggi, lebar = img.shape[:2]
        waktu = rata_rata_waktu(lambda: bicubic(img, SCALE), args.ulang)
        baris.append([nama, f"{lebar}x{tinggi}", f"{lebar * SCALE}x{tinggi * SCALE}",
                      "bicubic", "cpu", "-", "-", f"{waktu:.3f}", "-"])

    for device in daftar_device:
        s = dataclasses.replace(
            settings, device=device, use_half=settings.use_half and device == "cuda"
        )
        upscaler = Upscaler(s)

        for jenis in args.jenis:
            # Pemanasan pada potongan kecil: memuat model dan menyiapkan kernel,
            # supaya waktu pengukuran tidak ikut menghitung inisialisasi.
            print(f"[{device}] {MODEL_CONFIG[jenis]['nama']}: pemanasan...", file=sys.stderr)
            upscaler.upscale(gambar[0][1][:64, :64].copy(), jenis)

            for nama, img in gambar:
                tinggi, lebar = img.shape[:2]
                print(f"[{device}] {MODEL_CONFIG[jenis]['nama']}: {nama}...", file=sys.stderr)

                if device == "cuda":
                    torch.cuda.reset_peak_memory_stats()
                waktu = rata_rata_waktu(lambda: upscaler.upscale(img, jenis), args.ulang)
                vram = (f"{torch.cuda.max_memory_allocated() / 1024**2:.0f}"
                        if device == "cuda" else "-")

                baris.append([nama, f"{lebar}x{tinggi}", f"{lebar * SCALE}x{tinggi * SCALE}",
                              MODEL_CONFIG[jenis]["nama"], device, str(s.tile),
                              str(s.use_half), f"{waktu:.2f}", vram])

    tabel = ["| " + " | ".join(KOLOM) + " |",
             "|" + "|".join("---" for _ in KOLOM) + "|"]
    tabel += ["| " + " | ".join(b) + " |" for b in baris]
    teks = "\n".join(tabel)

    print(teks)
    if args.simpan:
        args.simpan.parent.mkdir(parents=True, exist_ok=True)
        args.simpan.write_text(teks + "\n", encoding="utf-8")
        print(f"\nTabel disimpan ke {args.simpan}", file=sys.stderr)


if __name__ == "__main__":
    main()
