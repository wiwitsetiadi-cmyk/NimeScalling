# NimeScaling

Upscaler gambar 4x berbasis [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN), dengan backend FastAPI, antarmuka React, dan evaluasi PSNR/SSIM terhadap bicubic.

## Fitur

- Dua model: `foto` (RealESRGAN_x4plus) dan `anime` (RealESRGAN_x4plus_anime_6B)
- Antrean job dengan satu worker, hasil sementara dihapus otomatis
- Slider Before/After dan unduhan hasil AI maupun bicubic
- Validasi file berdasarkan isi gambar, bukan ekstensi
- API evaluasi PSNR/SSIM (belum ada di antarmuka)

## Teknologi

| Bagian | Teknologi |
|---|---|
| Backend | Python 3.12, FastAPI, PyTorch, Real-ESRGAN |
| Frontend | React, TypeScript, Vite, Tailwind CSS v4 |
| Pengujian | Pytest (model dipalsukan) dan uji mutasi |

## Menjalankan Secara Lokal

### Backend

```bash
git clone https://github.com/wiwitsetiadi-cmyk/NimeScalling.git
cd NimeScalling/backend
python -m venv .venv
.venv\Scripts\Activate.ps1      # Windows PowerShell
```

Pasang PyTorch sesuai perangkatmu lewat [pytorch.org](https://pytorch.org), lalu:

```bash
pip install -r requirements.txt
python scripts/install_deps.py
python scripts/download_weights.py
uvicorn app.main:app
```

Konfigurasi ada di `backend/.env` (lihat `.env.example`). Batas sisi gambar bawaan 512 px (`MAX_INPUT_SIDE`).

### Frontend

Di terminal kedua, dari folder utama proyek:

```bash
cd frontend
npm install
npm run dev
```

Buka alamat yang ditampilkan Vite. Request `/api` diteruskan ke `http://127.0.0.1:8000`.

## API

| Endpoint | Fungsi |
|---|---|
| `POST /api/jobs` | Unggah gambar (`file`, `model`, `compare`) |
| `GET /api/jobs/{id}` | Status job |
| `GET /api/jobs/{id}/result?variant=ai\|bicubic` | Hasil PNG |
| `POST /api/evaluate` | Evaluasi dari gambar referensi |
| `GET /api/evaluate/{id}` | Hasil evaluasi |
| `GET /api/health` | Status server dan batas aktif |

## Performa

RTX 3050 Laptop (4 GB), input 477x512 px:

| Model | GPU | CPU |
|---|---|---|
| Foto | 2,04 detik | 68,75 detik |
| Anime | 0,69 detik | 22,54 detik |

Rincian: [docs/benchmark.md](docs/benchmark.md)

## Evaluasi

Rata-rata pada 5 foto, ruang warna RGB:

| Metode | PSNR (dB) | SSIM |
|---|---|---|
| Bicubic | 33,53 | 0,9003 |
| Real-ESRGAN foto | 30,33 | 0,8607 |
| Real-ESRGAN anime | 27,91 | 0,8147 |

Bicubic unggul pada metrik ini. PSNR/SSIM mengukur kemiripan piksel, bukan ketajaman yang dirasakan, dan model GAN tidak dilatih untuk memaksimalkannya. Sampelnya kecil, hanya foto, tanpa ilustrasi, sehingga model anime belum dinilai pada jenis gambar sasarannya.

Rincian: [docs/evaluasi.md](docs/evaluasi.md) dan [docs/analisis_evaluasi.md](docs/analisis_evaluasi.md)

## Pengujian

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
python scripts/mutation_check.py
```

## Keterbatasan

- Job tidak bisa dibatalkan, dan restart server menghapus semua job
- Gambar yang melebihi batas ditolak, tidak diperkecil otomatis
- Belum ada tes otomatis untuk frontend
- Belum di-deploy
