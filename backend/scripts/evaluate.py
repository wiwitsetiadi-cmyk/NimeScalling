"""Evaluasi PSNR/SSIM: bicubic vs Real-ESRGAN pada satu folder gambar uji.

Dari folder backend:
    python scripts/evaluate.py dataset_uji
    python scripts/evaluate.py dataset_uji --keluar ../docs/evaluasi.md --model foto
Gambar di folder adalah referensi HR; skrip memperkecilnya 4x sendiri.
"""
import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.evaluation import evaluasi  # noqa: E402

EKSTENSI = {".jpg", ".jpeg", ".png", ".webp"}
METRIK = ("psnr", "ssim", "psnr_y", "ssim_y")
LABEL = {"bicubic": "Bicubic", "ai_foto": "Real-ESRGAN foto", "ai_anime": "Real-ESRGAN anime"}


def jalankan(folder, metode, baca, maks_lr=None):
    """Evaluasi semua gambar di `folder`. Mengembalikan (baris, dilewati)."""
    baris, dilewati = [], []
    for path in sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in EKSTENSI):
        try:
            hasil = evaluasi(baca(path), metode, maks_sisi_lr=maks_lr)
        except (ValueError, OSError) as e:
            dilewati.append((path.name, str(e)))
            continue
        baris.append({"gambar": path.name, **hasil})
    return baris, dilewati


def rata_rata(baris):
    """Rata-rata aritmetika tiap metrik per metode (nilai dB per gambar dirata-rata)."""
    nama = list(baris[0]["hasil"])
    return {
        m: {k: sum(b["hasil"][m][k] for b in baris) / len(baris) for k in METRIK} for m in nama
    }


def _f(nilai, desimal):
    return "∞" if nilai == float("inf") else f"{nilai:.{desimal}f}"


def _tabel(judul_kolom, isi):
    return "\n".join(
        ["| " + " | ".join(judul_kolom) + " |", "|" + "---|" * len(judul_kolom)]
        + ["| " + " | ".join(r) + " |" for r in isi]
    )


def buat_markdown(baris, dilewati, kondisi):
    if not baris:
        raise ValueError("tidak ada gambar yang berhasil dievaluasi")
    kolom = ["Metode", "PSNR (dB)", "SSIM", "PSNR-Y (dB)", "SSIM-Y"]

    def sel(h):
        return [_f(h["psnr"], 2), _f(h["ssim"], 4), _f(h["psnr_y"], 2), _f(h["ssim_y"], 4)]

    bagian = ["# Evaluasi PSNR/SSIM", "", "## Kondisi pengukuran", ""]
    bagian += [f"- {k}: {v}" for k, v in kondisi.items()] + ["", "## Per gambar", ""]
    for b in baris:
        tinggi, lebar = b["ukuran_hr"]
        bagian += [f"### {b['gambar']} (HR {lebar}x{tinggi}, LR {b['ukuran_lr'][1]}x{b['ukuran_lr'][0]})", ""]
        bagian += [_tabel(kolom, [[LABEL.get(m, m)] + sel(h) for m, h in b["hasil"].items()]), ""]
    bagian += [f"## Rata-rata ({len(baris)} gambar)", ""]
    bagian += [_tabel(kolom, [[LABEL.get(m, m)] + sel(h) for m, h in rata_rata(baris).items()]), ""]
    if dilewati:
        bagian += ["## Dilewati", ""] + [f"- {n}: {alasan}" for n, alasan in dilewati] + [""]
    return "\n".join(bagian)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--keluar", default=str(Path(__file__).resolve().parents[2] / "docs" / "evaluasi.md"))
    ap.add_argument("--model", nargs="+", choices=["foto", "anime"], default=["foto", "anime"])
    ap.add_argument("--maks-lr", type=int, default=None, help="batas sisi LR (default: tanpa batas)")
    a = ap.parse_args()

    # impor berat hanya di sini agar jalankan/buat_markdown bisa diuji tanpa GPU
    import importlib.metadata as md

    import torch
    from app.config import load_settings
    from app.upscaler import Upscaler, baca_gambar

    s = load_settings()
    up = Upscaler(s)
    metode = {f"ai_{j}": (lambda lr, j=j: up.upscale(lr, j)) for j in a.model}
    kondisi = {
        "Tanggal": date.today().isoformat(),
        "Device": f"{s.device} (fp16={s.use_half})",
        "Tile / tile_pad": f"{s.tile} / {s.tile_pad}",
        "Versi": f"torch {torch.__version__}, realesrgan {md.version('realesrgan')}, basicsr {md.version('basicsr')}",
        "Perkecilan": "Pillow BICUBIC (antialias), 4x, sisi dipotong ke kelipatan 4",
        "Pembesaran bicubic": "cv2.INTER_CUBIC",
        "Metrik": "PSNR/SSIM di RGB; kolom Y = kanal Y BT.601 dibulatkan ke uint8",
    }
    baris, dilewati = jalankan(a.folder, metode, baca_gambar, a.maks_lr)
    for n, alasan in dilewati:
        print(f"DILEWATI {n}: {alasan}")
    teks = buat_markdown(baris, dilewati, kondisi)
    Path(a.keluar).parent.mkdir(parents=True, exist_ok=True)
    Path(a.keluar).write_text(teks, encoding="utf-8")
    print(f"{len(baris)} gambar dievaluasi -> {a.keluar}")


if __name__ == "__main__":
    main()
