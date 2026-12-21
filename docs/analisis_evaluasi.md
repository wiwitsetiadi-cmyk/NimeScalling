# Evaluasi kualitas: bicubic vs Real-ESRGAN

## Ringkasan

Pada 5 foto beresolusi tinggi dari Pexels, **bicubic lebih akurat daripada Real-ESRGAN** terhadap gambar aslinya.

- Dari 20 perbandingan model foto vs bicubic (5 gambar x 4 metrik), bicubic menang 19. Satu-satunya pengecualian: SSIM kanal Y pada foto sue-hsu (0,8604 vs 0,8563).
- Model anime tidak mengalahkan bicubic pada satu pun dari 20 perbandingan, dan lebih rendah dari model foto pada 19 dari 20 (pengecualian: SSIM RGB pada foto seven11nash, 0,9264 vs 0,9226).
- Rata-rata PSNR: bicubic 33,53 dB, model foto 30,33 dB (-3,20 dB), model anime 27,91 dB (-5,63 dB).

Ini bukan klaim bahwa Real-ESRGAN "buruk". Metrik ini hanya mengukur kemiripan piksel dengan aslinya, dan uji ini hanya mencakup foto beresolusi tinggi. Keterbatasan lengkap ada di bagian akhir.

## Cara pengukuran

1. Foto referensi (HR) dipotong ke kelipatan 4, lalu diperkecil 4x dengan Pillow BICUBIC (dengan antialias).
2. Hasil perkecilan (LR) dibesarkan 4x dengan tiga cara: bicubic (`cv2.INTER_CUBIC`), Real-ESRGAN `x4plus` (foto), dan Real-ESRGAN `x4plus_anime_6B` (anime).
3. Tiap hasil dibandingkan dengan HR asli: PSNR dan SSIM di RGB, serta versi kanal Y (BT.601, dibulatkan ke uint8).
4. SSIM memakai jendela Gaussian 11x11, sigma 1,5 (Wang et al. 2004), dan sudah dicocokkan dengan implementasi independen di tes.

Mesin: RTX 3050 Laptop (4 GB), fp16, tile 200, torch 2.16.0+cu132. Satu kali jalan.
Reproduksi: `python scripts/evaluate.py dataset_uji`. Tabel lengkap (termasuk PSNR-Y dan SSIM-Y) ada di `docs/evaluasi.md`.

## Dataset uji

Lima foto dari Pexels (Pexels License). Foto aslinya tidak disertakan di repo; unduh manual dari halaman foto tiap ID. Kredit mengikuti nama pengguna Pexels pada nama file.

| Gambar | HR (px) | LR (px) | Pengguna Pexels | ID foto |
|---|---|---|---|---|
| pexels-mortywalker-9693894 | 3264x4896 | 816x1224 | mortywalker | 9693894 |
| pexels-nathanjhilton-31002116 | 2164x3248 | 541x812 | nathanjhilton | 31002116 |
| pexels-seven11nash-1000485 | 4000x6000 | 1000x1500 | seven11nash | 1000485 |
| pexels-sue-hsu-721218065-35911710 | 3748x5568 | 937x1392 | sue-hsu | 35911710 |
| pexels-talharesitoglu-34714509 | 3776x5664 | 944x1416 | talharesitoglu | 34714509 |

## Hasil

Format sel: PSNR (dB) / SSIM, dihitung di RGB.

| Gambar | Bicubic | Real-ESRGAN foto | Real-ESRGAN anime |
|---|---|---|---|
| mortywalker | **38,74 / 0,9165** | 33,44 / 0,8811 | 30,51 / 0,8656 |
| nathanjhilton | **28,75 / 0,9517** | 27,66 / 0,8956 | 23,98 / 0,7536 |
| seven11nash | **42,22 / 0,9648** | 36,53 / 0,9226 | 34,81 / 0,9264 |
| sue-hsu | **29,80 / 0,8323** | 28,65 / 0,8125 | 26,51 / 0,7757 |
| talharesitoglu | **28,16 / 0,8362** | 25,38 / 0,7917 | 23,72 / 0,7523 |
| **Rata-rata** | **33,53 / 0,9003** | 30,33 / 0,8607 | 27,91 / 0,8147 |

Selisih PSNR terhadap bicubic (dB):

| Gambar | Model foto | Model anime |
|---|---|---|
| mortywalker | -5,30 | -8,23 |
| nathanjhilton | -1,09 | -4,77 |
| seven11nash | -5,69 | -7,41 |
| sue-hsu | -1,15 | -3,29 |
| talharesitoglu | -2,78 | -4,44 |

**Pola yang terlihat (5 gambar, jadi hanya indikasi):** semakin tinggi skor bicubic, semakin besar kekalahan model AI. Pada dua foto dengan PSNR bicubic di atas 38 dB (seven11nash 42,22 dan mortywalker 38,74), selisih model foto lebih dari 5 dB. Pada tiga foto dengan PSNR bicubic sekitar 28 sampai 30 dB, selisihnya 1 sampai 3 dB.

**Selisih RGB vs Y pada SSIM.** Pada kesepuluh kombinasi (2 model AI x 5 foto), SSIM kanal Y minus SSIM RGB lebih besar daripada milik bicubic. Artinya kesalahan hasil AI lebih banyak berada di kanal warna daripada di kecerahan. Contoh terbesar: model anime pada nathanjhilton (SSIM RGB 0,7536 vs SSIM-Y 0,9275, selisih 0,174; bicubic hanya 0,008).

## Pengamatan pada crop (80x80 px di koordinat 300, 200)

Crop dipilih manual dari area yang berisi detail. Dua foto lain (seven11nash dan talharesitoglu) tidak disertakan karena area contohnya hampir kosong (hitam atau putih polos). Karena itu crop di bawah tidak mewakili seluruh dataset.

Urutan panel: Asli, Bicubic, Real-ESRGAN foto, Real-ESRGAN anime. "Variasi halus" adalah simpangan baku selisih luminans terhadap versi 3x3 yang diperhalus, dinyatakan sebagai persen dari referensi (100% = sama dengan aslinya). Ini ukuran kasar pada satu crop.

![Crop mortywalker: bokeh hijau-kuning berbutir](img/pexels-mortywalker-9693894_x300_y200.png)

*mortywalker: latar buram hijau-kuning dengan butiran halus pada aslinya. Ketiga metode menghilangkan sebagian besar butiran (variasi halus: bicubic 20%, foto 31%, anime 29%). Model anime menggeser warna sedikit (G -2,5, B +2,2 dari skala 255) dan menurunkan saturasi rata-rata (44,6% vs 52,9%), sementara bercak kuning terlihat lebih pekat.*

![Crop sue-hsu: permukaan oranye-cokelat dengan sorotan](img/pexels-sue-hsu-721218065-35911710_x300_y200.png)

*sue-hsu: permukaan oranye-cokelat bergaris vertikal dengan sorotan kuning. Bicubic meratakan tekstur (variasi halus 25%), model foto mempertahankan sebagian (78%), model anime menghasilkan variasi lebih besar dari aslinya (115%). Tepi sorotan tampak lebih tegas pada kedua model AI. Warna naik sedikit pada model foto (R +3,2, G +2,6, B +1,0).*

![Crop nathanjhilton: area gelap dengan garis lengkung](img/pexels-nathanjhilton-31002116_x300_y200.png)

*nathanjhilton: area sangat gelap dengan garis lengkung hitam, sehingga perbedaan di crop ini halus. Kedua model AI menghasilkan variasi halus lebih besar dari aslinya (foto 120%, anime 131%), sedangkan bicubic hanya 40%. Garis lengkung tampak lebih tebal dan pekat pada model anime.*

Pergeseran warna rata-rata pada ketiga crop ini kecil (paling besar sekitar 3 level dari 255). Jadi selisih RGB vs Y yang besar di atas kemungkinan bukan pergeseran warna menyeluruh, melainkan kesalahan warna yang bersifat lokal. Itu dugaan yang belum diuji.

## Interpretasi (hati-hati)

- **PSNR dan SSIM mengukur kesetiaan piksel terhadap referensi, bukan ketajaman yang dirasakan.** Model GAN seperti Real-ESRGAN dilatih dengan loss persepsi dan degradasi sintetis yang kompleks, bukan untuk memaksimalkan PSNR pada perkecilan bersih. Karena itu skor PSNR yang lebih rendah dari bicubic pada uji ini wajar. Ini konteks dari rancangan model, bukan sesuatu yang diuji di sini.
- **Referensi berupa foto kamera yang berbutir.** Butiran acak itu tidak bisa ditebak dari versi kecilnya oleh metode mana pun. Hasil yang halus (bicubic) cenderung punya kesalahan piksel lebih kecil daripada hasil yang menambah detail baru, karena detail tambahan yang tidak persis sama dengan aslinya menambah kesalahan.
- **Model anime lebih rendah daripada model foto pada hampir semua perbandingan.** Itu tidak mengejutkan karena seluruh dataset adalah foto. Uji ini tidak bisa menilai model anime pada gambar yang memang dirancang untuknya.
- **Pergeseran warna** muncul di beberapa crop tetapi kecil. Penyebab kesalahan warna yang lebih besar pada hasil AI belum diketahui.

## Keterbatasan

1. Hanya 5 foto, dan semuanya foto. Tidak ada ilustrasi, sehingga model anime tidak dinilai pada kasus yang dirancang untuknya. Pengamatan informal awal pada beberapa ilustrasi pihak ketiga (tidak dibagikan, tidak dilaporkan di sini) mengarah ke pola yang berbeda, jadi kesimpulan "bicubic lebih akurat" hanya berlaku untuk jenis gambar yang diuji.
2. Referensi adalah foto kamera 16 sampai 24 megapiksel, sangat berbeda dari gambar yang biasa diunggah pengguna (kecil dan terkompresi). Hasilnya belum menggambarkan skenario pemakaian aplikasi.
3. Perkecilan bersih (Pillow bicubic) berbeda dari degradasi dunia nyata, padahal Real-ESRGAN dilatih untuk degradasi yang lebih kompleks.
4. Satu mesin, satu kali jalan, fp16 di GPU. fp16 bisa sedikit mengubah angka.
5. Crop bersifat anekdotal: satu crop per gambar, dipilih manual, hanya 3 dari 5 foto.
6. Tidak ada metrik persepsi (misalnya LPIPS) dan tidak ada penilaian manusia, sehingga "tampak lebih tajam" tidak diukur.
7. Endpoint `/api/evaluate` membatasi referensi sampai 2048 px, sehingga foto-foto ini hanya bisa dievaluasi lewat `scripts/evaluate.py`, yang tidak punya batas.

## Mereproduksi crop

```text
python scripts/crop_compare.py dataset_uji/<gambar> --crop 300 200 80 80
```

Foto oleh pengguna Pexels mortywalker, nathanjhilton, dan sue-hsu, dengan Pexels License. Hanya crop hasil pengeditan yang disertakan di repo.
