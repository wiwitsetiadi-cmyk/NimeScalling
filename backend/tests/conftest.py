
"""Fixtures bersama untuk automated testing NimeScalling."""

from io import BytesIO

import pytest
from PIL import Image

from app.config import Settings
from tests.fakes import MockUpscaler


@pytest.fixture
def test_temp_dir(tmp_path):
    """Direktori penyimpanan khusus testing."""
    folder = tmp_path / "nimescalling-test-tmp"
    folder.mkdir()
    return folder


@pytest.fixture
def test_settings(tmp_path, test_temp_dir):
    """Konfigurasi backend khusus testing."""

    return Settings(
        device="cpu",
        use_half=False,
        max_input_side=512,
        tile=200,
        tile_pad=10,
        ttl_seconds=3600,
        weights_dir=tmp_path / "weights",
        max_upload_mb=10,
        max_queue=5,
        temp_dir=test_temp_dir,
    )


def buat_gambar_bytes(format_gambar="PNG", ukuran=(16, 12)):
    """Membuat gambar valid dalam bentuk bytes."""

    buffer = BytesIO()

    Image.new(
        "RGB",
        ukuran,
        color=(100, 150, 200),
    ).save(buffer, format=format_gambar)

    return buffer.getvalue()


@pytest.fixture
def sample_image():
    """Gambar PNG valid untuk testing."""
    return buat_gambar_bytes("PNG")


@pytest.fixture
def sample_jpeg():
    """Gambar JPEG valid untuk testing."""
    return buat_gambar_bytes("JPEG")


@pytest.fixture
def sample_webp():
    """Gambar WebP valid untuk testing."""
    return buat_gambar_bytes("WEBP")


@pytest.fixture
def client(monkeypatch, test_settings):
    """FastAPI TestClient dengan Mock Upscaler."""

    from fastapi.testclient import TestClient
    from app import main

    # Mengganti konfigurasi aplikasi dengan konfigurasi testing.
    monkeypatch.setattr(
        main,
        "load_settings",
        lambda: test_settings,
    )

    # Mengganti Real-ESRGAN dengan Mock Upscaler.
    monkeypatch.setattr(
        main,
        "Upscaler",
        MockUpscaler,
    )

    # Lifespan asli tetap dijalankan.
    with TestClient(main.app) as test_client:
        yield test_client


@pytest.fixture
def mock_upscaler(client):
    """Mengakses Mock Upscaler yang digunakan aplikasi."""
    return client.app.state.manager.upscaler
