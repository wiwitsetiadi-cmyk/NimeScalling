"""Fake components untuk automated testing NimeScalling."""

import threading

import cv2


class MockUpscaler:
    """Pengganti Real-ESRGAN tanpa membutuhkan model weights atau GPU."""

    SCALE = 4
    # Jaring pengaman: worker tidak boleh menggantung selamanya bila tes lupa melepas gerbang
    TIMEOUT_GERBANG = 10

    def __init__(self, settings):
        self.settings = settings
        self.fail = False
        self.jenis_diproses = []

        self.panggilan = []                # (jenis, (tinggi, lebar)) menurut urutan masuk
        self.mulai = threading.Event()     # menyala saat inferensi pertama dimulai
        self.gerbang = threading.Event()   # terbuka = inferensi langsung jalan
        self.gerbang.set()
        self._kunci = threading.Lock()
        self.aktif = 0                     # inferensi yang sedang berjalan
        self.maks_aktif = 0                # puncaknya; worker tunggal harus tetap 1

    def tahan(self):
        """Tutup gerbang: inferensi berikutnya berhenti sampai lepas() dipanggil."""
        self.gerbang.clear()

    def lepas(self):
        self.gerbang.set()

    def muat_semua(self):
        """Tidak memuat model AI sungguhan."""
        pass

    def upscale(self, img, jenis):
        """Menghasilkan gambar 4x untuk kebutuhan testing."""

        if jenis not in ("foto", "anime"):
            raise ValueError(
                f'jenis harus "foto" atau "anime", didapat "{jenis}".'
            )

        with self._kunci:
            self.panggilan.append((jenis, img.shape[:2]))
            self.aktif += 1
            self.maks_aktif = max(self.maks_aktif, self.aktif)
            self.mulai.set()

        try:
            if not self.gerbang.wait(self.TIMEOUT_GERBANG):
                raise TimeoutError("Gerbang MockUpscaler tidak dilepas oleh tes.")

            if self.fail:
                raise RuntimeError("Simulasi kegagalan pemrosesan.")

            tinggi, lebar = img.shape[:2]
            hasil = cv2.resize(
                img,
                (lebar * self.SCALE, tinggi * self.SCALE),
                interpolation=cv2.INTER_NEAREST,
            )
            self.jenis_diproses.append(jenis)
            return hasil
        finally:
            with self._kunci:
                self.aktif -= 1
