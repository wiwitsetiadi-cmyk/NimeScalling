# NimeScalling: Frontend

Antarmuka web untuk memperbesar gambar 4x dengan Real-ESRGAN. Frontend ini berupa SPA statis yang memanggil REST API di `../backend`.

## Fitur

- Upload gambar (klik atau seret), dengan cek format, ukuran, dan dimensi sebelum dikirim
- Pilihan model `foto` atau `anime`, dengan pembanding bicubic (opsional)
- Status server dan panjang antrean, diperbarui berkala
- Status proses (tanpa persentase palsu) dan waktu berjalan
- Slider perbandingan gambar asli dan hasil AI
- Unduh hasil AI dan bicubic (PNG)

Evaluasi PSNR/SSIM belum punya halaman. Endpoint-nya tersedia di backend.

## Teknologi

Vite, React, TypeScript, dan Tailwind CSS v4. Memakai `fetch` dan React Hooks bawaan, tanpa router atau library state.

## Menjalankan

Butuh Node.js LTS (dikembangkan dengan v24) dan backend yang sudah berjalan.

Terminal 1, dari folder `backend` dengan virtual environment aktif:

```bash
uvicorn app.main:app
```

Terminal 2, dari folder `frontend`:

```bash
npm install
npm run dev
```

Buka alamat yang ditampilkan Vite (biasanya `http://localhost:5173`). Backend butuh waktu untuk memuat model; selama itu status terbaca `Offline`.

| Perintah | Fungsi |
|---|---|
| `npm run dev` | Server pengembangan |
| `npm run build` | Cek tipe dan build ke `dist/` |
| `npm run preview` | Menjalankan hasil build secara lokal |

## Koneksi ke backend

Semua request memakai path relatif `/api/...`. Saat pengembangan, Vite meneruskannya ke `http://127.0.0.1:8000` (lihat `vite.config.ts`).

**Deployment belum disiapkan.** Di production proxy ini tidak ada, jadi perlu salah satu dari: aturan rewrite `/api` di hosting, atau alamat backend yang bisa dikonfigurasi di `src/api/client.ts` ditambah CORS di backend.

## Struktur

```text
src/
├── api/client.ts              # request ke backend dan pesan error
├── types/api.ts               # tipe sesuai skema backend
├── hooks/
│   ├── useHealth.ts           # status server tiap 5 detik
│   └── useJob.ts              # kirim job dan state proses
├── lib/
│   ├── pantau.ts              # polling status job tiap 1 detik
│   └── validasi.ts            # cek file sebelum upload
├── components/
│   ├── Header.tsx             # judul dan status server
│   ├── UpscalePanel.tsx       # form
│   ├── Dropzone.tsx
│   ├── Kanvas.tsx             # idle, proses, gagal, selesai
│   ├── Hasil.tsx              # ambil hasil dan unduh
│   └── BeforeAfterSlider.tsx
├── App.tsx
├── index.css                  # token warna
└── main.tsx
```

## Perilaku yang perlu diketahui

- Batas ukuran dan dimensi dibaca dari `GET /api/health`, tidak ditulis tetap di frontend. Validasi penentu tetap di backend.
- Sisi "asli" pada slider adalah gambar input yang dibesarkan browser, bukan hasil bicubic.
- Hasil disimpan di memori browser. Refresh halaman atau memilih file lain menghapusnya dari layar.
- Job yang sudah dikirim tidak bisa dibatalkan.
- Jika backend dimulai ulang saat memproses, job hilang dan gambar perlu dikirim lagi.

## Desain

Tema gelap dongker dengan aksen kuning dan coral. Token warna ada di `src/index.css`. Font memakai `system-ui`.

## Pengujian

Belum ada tes otomatis di frontend. Pengecekan dilakukan secara manual.
