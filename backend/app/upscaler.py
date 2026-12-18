"""Upscaler Real-ESRGAN x4. Model dimuat sekali per jenis, lalu dipakai ulang.

Uji cepat dari folder backend:
    python -m app.upscaler <path_gambar> [foto|anime]
"""
import gc
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from basicsr.archs.rrdbnet_arch import RRDBNet
from PIL import Image, ImageOps
from realesrgan import RealESRGANer

from app.config import Settings, load_settings

SCALE = 4
BASE_URL = "https://github.com/xinntao/Real-ESRGAN/releases/download"

MODEL_CONFIG = {
    "foto": {
        "nama": "RealESRGAN_x4plus",
        "file": "RealESRGAN_x4plus.pth",
        "num_block": 23,
        "url": f"{BASE_URL}/v0.1.0/RealESRGAN_x4plus.pth",
        "ukuran_min": 60 * 1024 * 1024,
    },
    "anime": {
        "nama": "RealESRGAN_x4plus_anime_6B",
        "file": "RealESRGAN_x4plus_anime_6B.pth",
        "num_block": 6,
        "url": f"{BASE_URL}/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth",
        "ukuran_min": 15 * 1024 * 1024,
    },
}

# Urutan tile yang dicoba bila VRAM habis (sama seperti Cell 9)
TILE_DARURAT = (400, 200, 100, 50)


def baca_gambar(path):
    """Baca gambar, koreksi rotasi EXIF, kembalikan array BGR/BGRA uint8."""
    with Image.open(path) as pil:
        pil = ImageOps.exif_transpose(pil)

        if pil.mode in ("RGBA", "LA") or (pil.mode == "P" and "transparency" in pil.info):
            return cv2.cvtColor(np.array(pil.convert("RGBA")), cv2.COLOR_RGBA2BGRA)

        return cv2.cvtColor(np.array(pil.convert("RGB")), cv2.COLOR_RGB2BGR)


class Upscaler:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._model = {}

    def _muat(self, jenis):
        if jenis not in MODEL_CONFIG:
            raise ValueError(f'jenis harus "foto" atau "anime", didapat "{jenis}".')

        if jenis not in self._model:
            cfg = MODEL_CONFIG[jenis]
            s = self.settings
            path = s.weights_dir / cfg["file"]
            if not path.is_file():
                raise FileNotFoundError(
                    f"Bobot model tidak ditemukan: {path}. "
                    "Jalankan: python scripts/download_weights.py"
                )

            arsitektur = RRDBNet(
                num_in_ch=3, num_out_ch=3, num_feat=64,
                num_block=cfg["num_block"], num_grow_ch=32, scale=SCALE,
            )
            self._model[jenis] = RealESRGANer(
                scale=SCALE, model_path=str(path), model=arsitektur,
                tile=s.tile, tile_pad=s.tile_pad, pre_pad=0,
                half=s.use_half, device=s.device,
            )
        return self._model[jenis]

    def muat_semua(self):
        """Muat semua model sekarang (dipakai saat server start)."""
        for jenis in MODEL_CONFIG:
            self._muat(jenis)

    def upscale(self, img, jenis):
        """Upscale array BGR/BGRA uint8 sebesar x4. Mengembalikan array hasil."""
        upsampler = self._muat(jenis)

        tile_awal = upsampler.tile_size
        percobaan = [tile_awal] + [t for t in TILE_DARURAT if tile_awal == 0 or t < tile_awal]

        try:
            for tile in percobaan:
                upsampler.tile_size = tile
                try:
                    with torch.no_grad():
                        hasil, _ = upsampler.enhance(img, outscale=SCALE)
                    return hasil
                except torch.cuda.OutOfMemoryError:
                    gc.collect()
                    torch.cuda.empty_cache()
                    print(f"VRAM habis pada tile={tile}, mencoba tile lebih kecil...")
        finally:
            upsampler.tile_size = tile_awal

        raise RuntimeError(
            "VRAM habis di semua ukuran tile. Perkecil gambar input atau turunkan TILE."
        )


def _uji_cepat():
    if len(sys.argv) < 2:
        raise SystemExit("Pemakaian: python -m app.upscaler <path_gambar> [foto|anime]")

    path = Path(sys.argv[1])
    jenis = sys.argv[2] if len(sys.argv) > 2 else "foto"

    settings = load_settings()
    img = baca_gambar(path)
    tinggi, lebar = img.shape[:2]
    print(f"Input    : {path.name}, {lebar}x{tinggi} px")
    print(f"Model    : {MODEL_CONFIG[jenis]['nama']} | device={settings.device} "
          f"half={settings.use_half} tile={settings.tile}")

    upscaler = Upscaler(settings)

    mulai = time.time()
    upscaler._muat(jenis)
    print(f"Muat model : {time.time() - mulai:.1f} detik")

    if settings.device == "cuda":
        torch.cuda.reset_peak_memory_stats()

    mulai = time.time()
    hasil = upscaler.upscale(img, jenis)
    durasi = time.time() - mulai

    tinggi_h, lebar_h = hasil.shape[:2]
    print(f"Hasil      : {lebar_h}x{tinggi_h} px, {durasi:.1f} detik")
    if settings.device == "cuda":
        print(f"VRAM puncak: {torch.cuda.max_memory_allocated() / 1024**2:.0f} MB")

    folder = Path("output")
    folder.mkdir(exist_ok=True)
    keluar = folder / f"{path.stem}_x4.png"
    if not cv2.imwrite(str(keluar), hasil):
        raise IOError(f"Gagal menyimpan: {keluar}")
    print(f"Disimpan   : {keluar}")


if __name__ == "__main__":
    _uji_cepat()
