"""Pembantu tes yang bukan fixture."""
from io import BytesIO

import numpy as np
from PIL import Image


def gambar_derau(format_="PNG", ukuran=(16, 12), mode="RGB"):
    """Gambar berderau acak (seed tetap), dalam bentuk bytes.

    Derau membuat file tidak mengecil ekstrem, sehingga pemotongan byte benar-benar
    memutus data piksel. Bicubic dan nearest juga menghasilkan piksel berbeda.
    """
    lebar, tinggi = ukuran
    saluran = len(mode)
    acak = np.random.default_rng(0).integers(0, 256, (tinggi, lebar, saluran), dtype=np.uint8)
    pil = Image.fromarray(acak, mode)
    buffer = BytesIO()
    pil.save(buffer, format=format_)
    return buffer.getvalue()
