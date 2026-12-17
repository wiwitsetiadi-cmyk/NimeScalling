"""Pasang basicsr dan realesrgan dengan patch yang sama seperti Cell 2 notebook.

Jalankan dari dalam virtual environment, setelah PyTorch terpasang:
    python scripts/install_deps.py
"""
import importlib
import importlib.metadata as md
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPOS = {
    "basicsr": "https://github.com/XPixelGroup/BasicSR.git",
    "realesrgan": "https://github.com/xinntao/Real-ESRGAN.git",
}

# venv Python 3.12 tidak membawa setuptools, padahal dibutuhkan untuk
# pemasangan dengan --no-build-isolation.
ALAT_BUILD = ["setuptools", "wheel"]

PENDUKUNG = [
    "opencv-python", "Pillow", "tqdm", "matplotlib", "addict", "pyyaml",
    "scikit-image", "scipy", "yapf", "lmdb", "requests", "future",
]


def jalankan(perintah, cwd=None):
    hasil = subprocess.run(perintah, cwd=cwd, capture_output=True, text=True)
    return hasil.returncode == 0, hasil.stdout + hasil.stderr


def pip_install(*args):
    ok, keluaran = jalankan([sys.executable, "-m", "pip", "install", "-q", *args])
    if not ok:
        print("Gagal: pip install " + " ".join(args))
        print(keluaran[-2500:])
        raise SystemExit(1)


def pasang_dari_github(nama_paket, url, folder_kerja):
    path = folder_kerja / nama_paket

    ok, keluaran = jalankan(["git", "clone", "--depth", "1", url, str(path)])
    if not ok:
        print(keluaran[-1500:])
        raise SystemExit(f"Gagal clone repo {nama_paket}. Pastikan git terpasang.")

    versi = (path / "VERSION").read_text(encoding="utf-8").strip()
    angka = tuple(int(x) for x in re.findall(r"\d+", versi)[:3])

    # version.py dibuat manual karena setup.py asli gagal membacanya
    (path / nama_paket / "version.py").write_text(
        f"__version__ = '{versi}'\n"
        f"__gitsha__ = 'unknown'\n"
        f"version_info = {angka}\n",
        encoding="utf-8",
    )

    # Ganti pembaca versi di setup.py yang bermasalah
    setup_py = path / "setup.py"
    isi = setup_py.read_text(encoding="utf-8")
    isi = re.sub(r"return locals\(\)\[['\"]__version__['\"]\]", f"return '{versi}'", isi)
    setup_py.write_text(isi, encoding="utf-8")

    pip_install("--no-deps", "--no-build-isolation", str(path))
    print(f"{nama_paket} {versi} terpasang.")


def patch_functional_tensor():
    """torchvision baru menghapus functional_tensor, yang masih dipakai basicsr."""
    spec = importlib.util.find_spec("basicsr")
    if spec is None or spec.origin is None:
        raise SystemExit("basicsr tidak ditemukan setelah instalasi.")

    target = Path(spec.origin).parent / "data" / "degradations.py"
    isi = target.read_text(encoding="utf-8")
    lama = "torchvision.transforms.functional_tensor"
    baru = "torchvision.transforms.functional"

    if lama in isi:
        target.write_text(isi.replace(lama, baru), encoding="utf-8")
        print("Patch functional_tensor diterapkan.")
    else:
        print("Patch functional_tensor tidak diperlukan.")


def main():
    try:
        import torch
    except ImportError:
        raise SystemExit("PyTorch belum terpasang. Pasang dulu dari pytorch.org.")
    print(f"PyTorch {torch.__version__}, CUDA tersedia: {torch.cuda.is_available()}")

    print("[1/4] Alat build dan library pendukung...")
    pip_install(*ALAT_BUILD)
    pip_install(*PENDUKUNG)

    folder_kerja = Path(tempfile.mkdtemp(prefix="upscaler_build_"))
    try:
        print("[2/4] Memasang basicsr...")
        pasang_dari_github("basicsr", REPOS["basicsr"], folder_kerja)

        print("[3/4] Memasang realesrgan...")
        pasang_dari_github("realesrgan", REPOS["realesrgan"], folder_kerja)
    finally:
        shutil.rmtree(folder_kerja, ignore_errors=True)

    print("[4/4] Patch dan verifikasi...")
    importlib.invalidate_caches()
    patch_functional_tensor()

    try:
        from basicsr.archs.rrdbnet_arch import RRDBNet  # noqa: F401
        from realesrgan import RealESRGANer  # noqa: F401
    except Exception as e:
        raise SystemExit(f"Import gagal: {type(e).__name__}: {e}")

    print("=" * 50)
    print(f"basicsr    : {md.version('basicsr')}")
    print(f"realesrgan : {md.version('realesrgan')}")
    print("RRDBNet dan RealESRGANer berhasil di-import.")


if __name__ == "__main__":
    main()
