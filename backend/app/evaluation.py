"""Evaluasi kualitas: HR asli -> perkecil -> besarkan -> bandingkan dengan HR.

Semua gambar masuk/keluar berformat BGR uint8 (konvensi OpenCV, sama dengan
bicubic.py). Konversi ke RGB dilakukan di sini sebelum memanggil metrics.
"""
from typing import Callable

import math

import cv2
import numpy as np
from PIL import Image

from app import metrics
from app.bicubic import bicubic

SKALA = 4
Metode = Callable[[np.ndarray], np.ndarray]


def siapkan_referensi(hr: np.ndarray, skala: int = SKALA) -> np.ndarray:
    """Buang alfa, lalu potong (kiri-atas) agar sisi kelipatan `skala`."""
    if hr.dtype != np.uint8 or hr.ndim != 3 or hr.shape[2] not in (3, 4):
        raise ValueError("gambar harus uint8 berwarna (BGR/BGRA)")
    hr = hr[..., :3]
    tinggi, lebar = hr.shape[0] // skala * skala, hr.shape[1] // skala * skala
    if tinggi == 0 or lebar == 0:
        raise ValueError(f"gambar terlalu kecil untuk skala {skala}")
    return np.ascontiguousarray(hr[:tinggi, :lebar])


def perkecil(hr: np.ndarray, skala: int = SKALA) -> np.ndarray:
    """Perkecil bicubic dengan antialias (Pillow), seperti benchmark standar."""
    rgb = cv2.cvtColor(hr, cv2.COLOR_BGR2RGB)
    kecil = Image.fromarray(rgb).resize(
        (hr.shape[1] // skala, hr.shape[0] // skala), Image.Resampling.BICUBIC
    )
    return cv2.cvtColor(np.asarray(kecil), cv2.COLOR_RGB2BGR)


def evaluasi(
    hr: np.ndarray,
    metode: dict[str, Metode],
    skala: int = SKALA,
    maks_sisi_lr: int | None = None,
) -> dict:
    """Bandingkan bicubic (selalu ada) dan metode lain terhadap `hr`.

    `metode`: nama -> fungsi BGR(LR) -> BGR(HR). Nama "bicubic" dicadangkan.
    """
    if "bicubic" in metode:
        raise ValueError('nama "bicubic" dicadangkan')
    hr = siapkan_referensi(hr, skala)
    lr = perkecil(hr, skala)
    if maks_sisi_lr is not None and max(lr.shape[:2]) > maks_sisi_lr:
        raise ValueError(f"sisi LR {max(lr.shape[:2])} melebihi batas {maks_sisi_lr}")

    hr_rgb = cv2.cvtColor(hr, cv2.COLOR_BGR2RGB)
    hasil = {}
    for nama, fn in {"bicubic": lambda x: bicubic(x, skala), **metode}.items():
        keluar = fn(lr)
        if keluar.shape != hr.shape:
            raise ValueError(f"{nama}: ukuran {keluar.shape} != referensi {hr.shape}")
        hasil[nama] = metrics.hitung(hr_rgb, cv2.cvtColor(keluar, cv2.COLOR_BGR2RGB))
    return {"ukuran_hr": hr.shape[:2], "ukuran_lr": lr.shape[:2], "hasil": hasil}


def ke_json(hasil: dict) -> dict:
    """Salinan hasil `evaluasi` yang aman untuk JSON: inf -> None, tuple -> list."""
    return {
        "ukuran_hr": list(hasil["ukuran_hr"]),
        "ukuran_lr": list(hasil["ukuran_lr"]),
        "hasil": {
            m: {k: (v if math.isfinite(v) else None) for k, v in nilai.items()}
            for m, nilai in hasil["hasil"].items()
        },
    }
