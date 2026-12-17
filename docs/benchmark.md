# Benchmark

Mesin: RTX 3050 Laptop (4 GB VRAM), RAM 15,3 GB, Windows 11, PyTorch 2.16.0+cu132.
Input 477x512 px (hasil perkecilan ke batas 512 px), output 1908x2048 px, tile 200.

| Metode | Device | Half | Waktu (detik) | VRAM puncak (MB) |
|---|---|---|---|---|
| bicubic | cpu | - | 0,008 | - |
| RealESRGAN_x4plus (foto) | cuda | True | 2,04 | 469 |
| RealESRGAN_x4plus_anime_6B | cuda | True | 0,69 | 501 * |
| RealESRGAN_x4plus (foto) | cpu | False | 68,75 | - |
| RealESRGAN_x4plus_anime_6B | cpu | False | 22,54 | - |

* Model foto masih berada di memori saat model anime diukur.
Pengukuran CPU dilakukan satu kali (--ulang 1) pada satu gambar. Gambar uji
adalah foto, sehingga angka model anime hanya untuk perbandingan waktu.