"""Metrik kualitas gambar: PSNR dan SSIM (RGB dan kanal Y)."""
import numpy as np
from skimage.metrics import structural_similarity

DATA_RANGE = 255.0


def _siapkan(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    for x in (a, b):
        if x.dtype != np.uint8:
            raise ValueError("gambar harus bertipe uint8")
        if x.ndim not in (2, 3) or (x.ndim == 3 and x.shape[2] not in (3, 4)):
            raise ValueError("gambar harus HxW, HxWx3, atau HxWx4")
    # Kanal alfa dibuang: metrik hanya membandingkan warna.
    if a.ndim == 3:
        a = a[..., :3]
    if b.ndim == 3:
        b = b[..., :3]
    if a.shape != b.shape:
        raise ValueError(f"ukuran berbeda: {a.shape} vs {b.shape}")
    return a, b


def psnr(a: np.ndarray, b: np.ndarray) -> float:
    """PSNR dalam dB. Mengembalikan inf bila kedua gambar identik."""
    a, b = _siapkan(a, b)
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    if mse == 0:
        return float("inf")
    return float(10 * np.log10(DATA_RANGE**2 / mse))


def ssim(a: np.ndarray, b: np.ndarray) -> float:
    """SSIM rata-rata (jendela Gaussian sigma 1,5, sesuai Wang et al. 2004)."""
    a, b = _siapkan(a, b)
    return float(
        structural_similarity(
            a,
            b,
            data_range=DATA_RANGE,
            channel_axis=2 if a.ndim == 3 else None,
            gaussian_weights=True,
            sigma=1.5,
            use_sample_covariance=False,
        )
    )


def kanal_y(img: np.ndarray) -> np.ndarray:
    """Kanal Y (BT.601, rentang 16-235) sebagai float64, tanpa pembulatan."""
    if img.ndim != 3 or img.shape[2] not in (3, 4):
        raise ValueError("kanal_y butuh gambar berwarna")
    rgb = img[..., :3].astype(np.float64)
    return 16.0 + (65.481 * rgb[..., 0] + 128.553 * rgb[..., 1] + 24.966 * rgb[..., 2]) / 255.0


def _ke_uint8_y(y: np.ndarray) -> np.ndarray:
    return np.clip(np.rint(y), 0, 255).astype(np.uint8)


def hitung(a: np.ndarray, b: np.ndarray) -> dict:
    """PSNR/SSIM di RGB dan di kanal Y. Nilai PSNR bisa inf."""
    a, b = _siapkan(a, b)
    hasil = {"psnr": psnr(a, b), "ssim": ssim(a, b)}
    if a.ndim == 3:
        ya, yb = _ke_uint8_y(kanal_y(a)), _ke_uint8_y(kanal_y(b))
        hasil["psnr_y"] = psnr(ya, yb)
        hasil["ssim_y"] = ssim(ya, yb)
    return hasil
