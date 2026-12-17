"""Unduh bobot model Real-ESRGAN ke folder weights.

Pemakaian dari folder backend:
    python scripts/download_weights.py            (foto dan anime)
    python scripts/download_weights.py foto       (hanya satu model)
"""
import os
import sys
from pathlib import Path

import requests
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import load_settings  # noqa: E402
from app.upscaler import MODEL_CONFIG  # noqa: E402


def unduh(url, path, ukuran_min):
    if path.is_file() and path.stat().st_size >= ukuran_min:
        print(f"Sudah ada, dilewati : {path.name}")
        return

    path.unlink(missing_ok=True)  # buang file lama yang rusak atau tidak lengkap
    sementara = path.with_suffix(path.suffix + ".part")
    print(f"Mengunduh : {path.name}")

    try:
        with requests.get(url, stream=True, timeout=60, allow_redirects=True) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0))
            with open(sementara, "wb") as f, tqdm(
                total=total, unit="B", unit_scale=True, unit_divisor=1024,
                desc=path.name, leave=False,
            ) as bar:
                for potongan in r.iter_content(chunk_size=1024 * 1024):
                    f.write(potongan)
                    bar.update(len(potongan))
    except requests.exceptions.RequestException as e:
        sementara.unlink(missing_ok=True)
        raise SystemExit(f"Gagal mengunduh {path.name}: {e}")

    ukuran = sementara.stat().st_size
    if ukuran < ukuran_min:
        sementara.unlink()
        raise SystemExit(
            f"File {path.name} terlalu kecil ({ukuran} byte). "
            "Unduhan kemungkinan terputus, jalankan lagi."
        )

    os.replace(sementara, path)
    print(f"Selesai   : {path.name} ({ukuran / 1024**2:.1f} MB)")


def main():
    pilihan = sys.argv[1] if len(sys.argv) > 1 else "semua"
    if pilihan != "semua" and pilihan not in MODEL_CONFIG:
        raise SystemExit('Pilihan harus "foto", "anime", atau "semua".')

    folder = load_settings().weights_dir
    folder.mkdir(parents=True, exist_ok=True)

    daftar = list(MODEL_CONFIG) if pilihan == "semua" else [pilihan]
    for jenis in daftar:
        cfg = MODEL_CONFIG[jenis]
        unduh(cfg["url"], folder / cfg["file"], cfg["ukuran_min"])


if __name__ == "__main__":
    main()
