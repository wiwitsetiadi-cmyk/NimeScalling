"""Konfigurasi aplikasi.

Semua nilai punya default yang aman untuk CPU, dan bisa ditimpa lewat
environment variable atau file backend/.env.
"""
import os
from dataclasses import dataclass
from pathlib import Path

import torch
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _int(nama, default, minimum=0):
    nilai = int(os.environ.get(nama, default))
    if nilai < minimum:
        raise ValueError(f"{nama} harus >= {minimum}, didapat {nilai}.")
    return nilai


def _device():
    pilihan = os.environ.get("DEVICE", "auto").lower()
    if pilihan not in ("auto", "cuda", "cpu"):
        raise ValueError('DEVICE harus "auto", "cuda", atau "cpu".')
    if pilihan == "cuda" and not torch.cuda.is_available():
        raise ValueError("DEVICE=cuda, tetapi GPU CUDA tidak tersedia.")
    if pilihan == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return pilihan


@dataclass(frozen=True)
class Settings:
    device: str
    use_half: bool
    max_input_side: int   # sisi terpanjang input (px), lebih dari ini ditolak
    tile: int             # 0 = tanpa tile
    tile_pad: int
    ttl_seconds: int      # umur file sementara sebelum dihapus
    weights_dir: Path
    max_upload_mb: int    # ukuran maksimum file upload
    max_queue: int        # jumlah job yang boleh menunggu (di luar yang diproses)
    temp_dir: Path        # folder hasil sementara


def load_settings():
    device = _device()

    # fp16 hanya bermanfaat (dan aman) di GPU
    diminta = os.environ.get("USE_HALF", "auto").lower()
    if diminta not in ("auto", "true", "false"):
        raise ValueError('USE_HALF harus "auto", "true", atau "false".')
    use_half = device == "cuda" and diminta in ("auto", "true")

    return Settings(
        device=device,
        use_half=use_half,
        max_input_side=_int("MAX_INPUT_SIDE", 512, minimum=1),
        tile=_int("TILE", 200),
        tile_pad=_int("TILE_PAD", 10),
        ttl_seconds=_int("TTL_SECONDS", 3600, minimum=1),
        weights_dir=Path(os.environ.get("WEIGHTS_DIR", BASE_DIR / "weights")),
        max_upload_mb=_int("MAX_UPLOAD_MB", 10, minimum=1),
        max_queue=_int("MAX_QUEUE", 5, minimum=1),
        temp_dir=Path(os.environ.get("TEMP_DIR", BASE_DIR / "tmp")),
    )


if __name__ == "__main__":
    for nama, nilai in vars(load_settings()).items():
        print(f"{nama:15}: {nilai}")
