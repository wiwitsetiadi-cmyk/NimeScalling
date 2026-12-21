"""Uji "tes bisa gagal": rusakkan satu aturan pada SALINAN backend, lalu pastikan pytest merah.

Dijalankan dari folder backend (venv aktif):
    python scripts/mutation_check.py          # semua mutasi
    python scripts/mutation_check.py M1 M4    # sebagian

Kode asli di app/ tidak pernah diubah. Keluar dengan kode 1 bila ada mutasi yang lolos
(tes tetap hijau padahal aturannya dirusak), artinya ada celah pada tes.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent

# (id, deskripsi, file, teks asli (harus muncul tepat sekali), pengganti)
MUTASI = [
    ("M1", "validasi: cek format dimatikan", "app/validation.py",
     '    if format_ not in FORMAT_DIIZINKAN:\n        raise ValidasiGagal(415, "Format harus JPEG, PNG, atau WebP.")\n',
     '    pass\n'),
    ("M2", "validasi: batas memakai >= bukan >", "app/validation.py",
     'if max(lebar, tinggi) > settings.max_input_side:',
     'if max(lebar, tinggi) >= settings.max_input_side:'),
    ("M3", "validasi: tanpa decode penuh", "app/validation.py",
     'return baca_gambar(BytesIO(data))',
     'return __import__("numpy").zeros((tinggi, lebar, 3), dtype="uint8")'),
    ("M4", "antrean: MAX_QUEUE diabaikan", "app/jobs.py",
     'queue.Queue(maxsize=settings.max_queue)', 'queue.Queue()'),
    ("M5", "TTL: pembersih latar dimatikan", "app/jobs.py",
     '            self.bersihkan()\n', '            pass\n'),
    ("M6", "TTL: file hasil tidak dihapus", "app/jobs.py",
     '            self.storage.hapus(job_id)\n', '            pass\n'),
    ("M7", "job: gambar input tidak dibuang", "app/jobs.py",
     '            job.img = None\n', '            pass\n'),
    ("M8", "worker: mati saat job gagal", "app/jobs.py",
     '        except Exception:\n            log.exception("Job %s gagal", job.id)',
     '        except ZeroDivisionError:\n            log.exception("Job %s gagal", job.id)'),
    ("M9", "API: batas 413 dimatikan", "app/main.py",
     '    if len(data) > batas:\n', '    if False:\n'),
    ("M10", "API: cek job belum selesai dimatikan", "app/main.py",
     '    if job.status != "done":\n', '    if False:\n'),
]

# Fase 4 (metrik dan evaluasi). Dilaporkan terpisah dari M1-M10.
MUTASI_FASE4 = [
    ("M11", "metrics: rentang data 255 menjadi 256", "app/metrics.py",
     'DATA_RANGE = 255.0', 'DATA_RANGE = 256.0'),
    ("M12", "metrics: cek gambar identik dirusak", "app/metrics.py",
     '    if mse == 0:\n', '    if mse == 1:\n'),
    ("M13", "metrics: kanal alfa tidak dibuang", "app/metrics.py",
     'a = a[..., :3]', 'a = a'),
    ("M14", "metrics: koefisien kanal Y, R dan B tertukar", "app/metrics.py",
     '65.481 * rgb[..., 0] + 128.553 * rgb[..., 1] + 24.966 * rgb[..., 2]',
     '65.481 * rgb[..., 2] + 128.553 * rgb[..., 1] + 24.966 * rgb[..., 0]'),
    ("M15", "metrics: SSIM memakai jendela seragam, bukan Gaussian", "app/metrics.py",
     'gaussian_weights=True,', 'gaussian_weights=False,'),
    ("M16", "evaluation: tanpa pemotongan ke kelipatan 4", "app/evaluation.py",
     'tinggi, lebar = hr.shape[0] // skala * skala, hr.shape[1] // skala * skala',
     'tinggi, lebar = hr.shape[0], hr.shape[1]'),
    ("M17", "evaluation: perkecil tanpa antialias (NEAREST)", "app/evaluation.py",
     'Image.Resampling.BICUBIC', 'Image.Resampling.NEAREST'),
    ("M18", "evaluation: BGR dianggap RGB pada referensi", "app/evaluation.py",
     'hr_rgb = cv2.cvtColor(hr, cv2.COLOR_BGR2RGB)', 'hr_rgb = hr'),
    ("M19", "evaluation: batas LR memakai >=", "app/evaluation.py",
     'max(lr.shape[:2]) > maks_sisi_lr', 'max(lr.shape[:2]) >= maks_sisi_lr'),
    ("M20", "jobs: hasil evaluasi tidak lewat ke_json", "app/jobs.py",
     'job.hasil_evaluasi = ke_json(evaluasi(job.img, metode))',
     'job.hasil_evaluasi = evaluasi(job.img, metode)'),
    ("M21", "jobs: job evaluasi diberi jenis upscale", "app/jobs.py",
     'jenis="evaluate", models=tuple(models)', 'jenis="upscale", models=tuple(models)'),
    ("M22", "API: batas referensi tanpa faktor 4", "app/main.py",
     'settings.max_input_side * SCALE', 'settings.max_input_side'),
    ("M23", "API: sisi terpendek minimal 8 menjadi 7", "app/main.py",
     'MIN_SISI_EVALUASI = 8', 'MIN_SISI_EVALUASI = 7'),
    ("M24", "API: model keduanya hanya foto", "app/main.py",
     'models = ("foto", "anime") if model == "keduanya" else (model,)',
     'models = ("foto",) if model == "keduanya" else (model,)'),
    ("M25", "API: GET /api/jobs/{id} menerima job evaluasi", "app/main.py",
     '    if job is None or job.jenis != "upscale":\n        raise HTTPException(404, "Job tidak ditemukan atau sudah kedaluwarsa.")\n    return _ke_respons(job)',
     '    if job is None:\n        raise HTTPException(404, "Job tidak ditemukan atau sudah kedaluwarsa.")\n    return _ke_respons(job)'),
    ("M26", "API: hasil job biasa menerima job evaluasi", "app/main.py",
     '    if job is None or job.jenis != "upscale":\n        raise HTTPException(404, "Job tidak ditemukan atau sudah kedaluwarsa.")\n    if job.status == "failed":',
     '    if job is None:\n        raise HTTPException(404, "Job tidak ditemukan atau sudah kedaluwarsa.")\n    if job.status == "failed":'),
    ("M27", "API: GET /api/evaluate/{id} menerima job biasa", "app/main.py",
     'if job is None or job.jenis != "evaluate":', 'if job is None:'),
]
MUTASI += MUTASI_FASE4

ABAIKAN = shutil.ignore_patterns(
    ".venv", "venv", "__pycache__", ".pytest_cache", "weights", "tmp", "output", ".git",
    "dataset_uji",
)


def jalankan(id_, deskripsi, file, lama, baru):
    with tempfile.TemporaryDirectory() as tmp:
        salinan = Path(tmp) / "backend"
        shutil.copytree(BACKEND, salinan, ignore=ABAIKAN)

        target = salinan / file
        isi = target.read_text(encoding="utf-8")
        if isi.count(lama) != 1:
            return None, [f"teks asli muncul {isi.count(lama)}x di {file} (harus 1x); kode berubah?"]
        target.write_text(isi.replace(lama, baru), encoding="utf-8")

        try:
            r = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-W", "ignore"],
                cwd=salinan, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=300,
            )
        except subprocess.TimeoutExpired:
            return True, ["pytest melebihi 300 detik (dihitung terdeteksi)"]
        gagal = re.findall(r"^FAILED (\S+)", r.stdout, re.M)
        return bool(gagal), gagal


def main():
    pilih = set(sys.argv[1:])
    daftar = [m for m in MUTASI if not pilih or m[0] in pilih]
    if not daftar:
        raise SystemExit(f"ID tidak dikenal: {sorted(pilih)}")

    lolos = []
    for id_, deskripsi, file, lama, baru in daftar:
        terdeteksi, gagal = jalankan(id_, deskripsi, file, lama, baru)
        if terdeteksi is None:
            raise SystemExit(f"{id_}: {gagal[0]}")
        status = "TERDETEKSI" if terdeteksi else "LOLOS (tes tidak menangkapnya)"
        print(f"{id_:4} {deskripsi}\n     -> {status}")
        for nama in gagal[:4]:
            print(f"        {nama}")
        if len(gagal) > 4:
            print(f"        ... +{len(gagal) - 4} lagi")
        if not terdeteksi:
            lolos.append(id_)

    print()
    if lolos:
        print(f"Mutasi yang lolos: {', '.join(lolos)}")
        raise SystemExit(1)
    baru = sum(1 for m in daftar if m in MUTASI_FASE4)
    print(f"Semua {len(daftar)} mutasi terdeteksi "
          f"({len(daftar) - baru} Fase 3, {baru} Fase 4).")


if __name__ == "__main__":
    main()
