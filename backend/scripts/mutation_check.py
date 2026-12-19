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

ABAIKAN = shutil.ignore_patterns(
    ".venv", "venv", "__pycache__", ".pytest_cache", "weights", "tmp", "output", ".git",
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
    print(f"Semua {len(daftar)} mutasi terdeteksi.")


if __name__ == "__main__":
    main()
