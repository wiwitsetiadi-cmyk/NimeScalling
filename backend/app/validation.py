"""Validasi file upload berdasarkan isinya, bukan ekstensi atau header."""
from io import BytesIO

from PIL import Image, UnidentifiedImageError

from app.config import Settings
from app.upscaler import baca_gambar

FORMAT_DIIZINKAN = {"JPEG", "PNG", "WEBP"}


class ValidasiGagal(Exception):
    def __init__(self, status_code, detail):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def validasi_gambar(data: bytes, settings: Settings):
    """Kembalikan array BGR/BGRA uint8, atau lempar ValidasiGagal.

    400 = file rusak, 415 = bukan gambar yang didukung,
    422 = dimensi melebihi batas.
    """
    if not data:
        raise ValidasiGagal(400, "File kosong.")

    # Buka hanya untuk membaca header (format dan dimensi), belum decode piksel
    try:
        with Image.open(BytesIO(data)) as pil:
            format_ = pil.format
            lebar, tinggi = pil.size
    except UnidentifiedImageError:
        raise ValidasiGagal(415, "File bukan gambar yang dikenali.")
    except Image.DecompressionBombError:
        raise ValidasiGagal(422, "Dimensi gambar terlalu besar.")
    except Exception:
        raise ValidasiGagal(400, "File gambar rusak.")

    if format_ not in FORMAT_DIIZINKAN:
        raise ValidasiGagal(415, "Format harus JPEG, PNG, atau WebP.")

    if max(lebar, tinggi) > settings.max_input_side:
        raise ValidasiGagal(
            422,
            f"Sisi terpanjang gambar {max(lebar, tinggi)} px melebihi batas "
            f"{settings.max_input_side} px.",
        )

    # Decode penuh: file yang header-nya benar tetapi isinya terpotong gagal di sini
    try:
        return baca_gambar(BytesIO(data))
    except Exception:
        raise ValidasiGagal(400, "File gambar rusak.")
