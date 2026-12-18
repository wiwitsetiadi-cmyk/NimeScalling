"""Penyimpanan hasil sementara di disk. Satu folder per job."""
import shutil
from pathlib import Path

import cv2


class Storage:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        # Job disimpan di memori, jadi sisa file dari proses sebelumnya sudah yatim
        shutil.rmtree(self.folder, ignore_errors=True)
        self.folder.mkdir(parents=True, exist_ok=True)

    def path(self, job_id, nama):
        return self.folder / job_id / f"{nama}.png"

    def simpan(self, job_id, nama, img):
        target = self.path(job_id, nama)
        target.parent.mkdir(parents=True, exist_ok=True)

        ok, buffer = cv2.imencode(".png", img)
        if not ok:
            raise IOError(f"Gagal meng-encode hasil '{nama}' untuk job {job_id}.")
        target.write_bytes(buffer.tobytes())
        return target

    def hapus(self, job_id):
        shutil.rmtree(self.folder / job_id, ignore_errors=True)
