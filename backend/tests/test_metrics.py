import numpy as np
import pytest
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

from app import metrics


def _derau(h=64, w=64, seed=0):
    return np.random.default_rng(seed).integers(0, 256, (h, w, 3), dtype=np.uint8)


def _tambah_derau(img, sigma, seed=1):
    n = np.random.default_rng(seed).normal(0, sigma, img.shape)
    return np.clip(img + n, 0, 255).astype(np.uint8)


def test_identik():
    a = _derau()
    # errstate(raise) membuat pembagian dengan nol melempar FloatingPointError, apa pun
    # pengaturan numpy global. Tanpa cek mse == 0, pembagian itu terjadi.
    with np.errstate(all="raise"):
        assert metrics.psnr(a, a) == float("inf")
    assert metrics.ssim(a, a) == pytest.approx(1.0)


def test_psnr_nilai_manual():
    a = np.full((16, 16, 3), 100, np.uint8)
    b = np.full((16, 16, 3), 110, np.uint8)  # MSE = 100
    assert metrics.psnr(a, b) == pytest.approx(10 * np.log10(255**2 / 100))


def test_psnr_cocok_skimage():
    a = _derau()
    b = _tambah_derau(a, 10)
    assert metrics.psnr(a, b) == pytest.approx(peak_signal_noise_ratio(a, b, data_range=255))


def test_ssim_nilai_manual_gambar_rata():
    a = np.full((32, 32, 3), 100, np.uint8)
    b = np.full((32, 32, 3), 110, np.uint8)
    c1 = (0.01 * 255) ** 2
    harapan = (2 * 100 * 110 + c1) / (100**2 + 110**2 + c1)
    assert metrics.ssim(a, b) == pytest.approx(harapan)


def test_ssim_turun_saat_derau_naik():
    a = _derau()
    assert metrics.ssim(a, _tambah_derau(a, 5)) > metrics.ssim(a, _tambah_derau(a, 40))


def test_psnr_turun_saat_derau_naik():
    a = _derau()
    assert metrics.psnr(a, _tambah_derau(a, 5)) > metrics.psnr(a, _tambah_derau(a, 40))


def test_simetris():
    a, b = _derau(seed=0), _derau(seed=2)
    assert metrics.psnr(a, b) == pytest.approx(metrics.psnr(b, a))
    assert metrics.ssim(a, b) == pytest.approx(metrics.ssim(b, a))


def test_ukuran_berbeda_ditolak():
    with pytest.raises(ValueError, match="ukuran berbeda"):
        metrics.psnr(_derau(32, 32), _derau(32, 48))


def test_tipe_bukan_uint8_ditolak():
    a = _derau()
    with pytest.raises(ValueError, match="uint8"):
        metrics.psnr(a.astype(np.float32), a)


def test_kanal_alfa_diabaikan():
    a = _derau()
    b = _tambah_derau(a, 10)
    alfa_a = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    alfa_b = np.dstack([b, np.zeros(b.shape[:2], np.uint8)])
    assert metrics.psnr(alfa_a, alfa_b) == pytest.approx(metrics.psnr(a, b))
    assert metrics.ssim(alfa_a, alfa_b) == pytest.approx(metrics.ssim(a, b))


def test_abu_abu_2d():
    g = _derau()[..., 0]
    assert metrics.psnr(g, g) == float("inf")
    assert set(metrics.hitung(g, g)) == {"psnr", "ssim"}


def test_kanal_y_titik_acuan():
    putih = np.full((8, 8, 3), 255, np.uint8)
    hitam = np.zeros((8, 8, 3), np.uint8)
    abu = np.full((8, 8, 3), 128, np.uint8)
    assert metrics.kanal_y(putih)[0, 0] == pytest.approx(235.0)
    assert metrics.kanal_y(hitam)[0, 0] == pytest.approx(16.0)
    assert metrics.kanal_y(abu)[0, 0] == pytest.approx(16 + 219 * 128 / 255)


def test_hitung_kunci_dan_nilai():
    a = _derau()
    b = _tambah_derau(a, 10)
    h = metrics.hitung(a, b)
    assert set(h) == {"psnr", "ssim", "psnr_y", "ssim_y"}
    assert h["psnr"] == pytest.approx(metrics.psnr(a, b))
    assert h["psnr_y"] > h["psnr"] - 10  # sanity: Y tidak jauh melenceng


def test_gambar_terlalu_kecil_untuk_ssim():
    kecil = _derau(4, 4)
    with pytest.raises(ValueError):
        metrics.ssim(kecil, kecil)


def _ssim_wang(a, b):
    """Pembanding independen: SSIM Wang et al. 2004 (Gaussian 11x11, sigma 1,5), area 'valid'."""
    from scipy.signal import convolve2d

    a, b = a.astype(np.float64), b.astype(np.float64)
    g = np.exp(-((np.arange(11) - 5) ** 2) / (2 * 1.5**2))
    kernel = np.outer(g / g.sum(), g / g.sum())

    def f(x):
        return convolve2d(x, kernel, mode="valid")

    mu_a, mu_b = f(a), f(b)
    s_aa, s_bb, s_ab = f(a * a) - mu_a**2, f(b * b) - mu_b**2, f(a * b) - mu_a * mu_b
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    peta = ((2 * mu_a * mu_b + c1) * (2 * s_ab + c2)) / ((mu_a**2 + mu_b**2 + c1) * (s_aa + s_bb + c2))
    return peta.mean()


def test_ssim_cocok_implementasi_wang_independen():
    a = _derau(48, 48)
    b = _tambah_derau(a, 25)
    harapan_abu = _ssim_wang(a[..., 0], b[..., 0])
    assert metrics.ssim(a[..., 0], b[..., 0]) == pytest.approx(harapan_abu, abs=1e-6)
    rata_kanal = np.mean([_ssim_wang(a[..., c], b[..., c]) for c in range(3)])
    assert metrics.ssim(a, b) == pytest.approx(rata_kanal, abs=1e-6)
