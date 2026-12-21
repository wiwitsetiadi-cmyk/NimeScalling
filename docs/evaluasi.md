# Evaluasi PSNR/SSIM

## Kondisi pengukuran

- Tanggal: 2026-12-20
- Device: cuda (fp16=True)
- Tile / tile_pad: 200 / 10
- Versi: torch 2.16.0+cu132, realesrgan 0.3.0, basicsr 1.4.2
- Perkecilan: Pillow BICUBIC (antialias), 4x, sisi dipotong ke kelipatan 4
- Pembesaran bicubic: cv2.INTER_CUBIC
- Metrik: PSNR/SSIM di RGB; kolom Y = kanal Y BT.601 dibulatkan ke uint8

## Per gambar

### pexels-mortywalker-9693894.jpg (HR 3264x4896, LR 816x1224)

| Metode | PSNR (dB) | SSIM | PSNR-Y (dB) | SSIM-Y |
|---|---|---|---|---|
| Bicubic | 38.74 | 0.9165 | 40.15 | 0.9355 |
| Real-ESRGAN foto | 33.44 | 0.8811 | 36.06 | 0.9170 |
| Real-ESRGAN anime | 30.51 | 0.8656 | 33.04 | 0.9031 |

### pexels-nathanjhilton-31002116.jpg (HR 2164x3248, LR 541x812)

| Metode | PSNR (dB) | SSIM | PSNR-Y (dB) | SSIM-Y |
|---|---|---|---|---|
| Bicubic | 28.75 | 0.9517 | 29.85 | 0.9601 |
| Real-ESRGAN foto | 27.66 | 0.8956 | 29.51 | 0.9551 |
| Real-ESRGAN anime | 23.98 | 0.7536 | 25.70 | 0.9275 |

### pexels-seven11nash-1000485.jpg (HR 4000x6000, LR 1000x1500)

| Metode | PSNR (dB) | SSIM | PSNR-Y (dB) | SSIM-Y |
|---|---|---|---|---|
| Bicubic | 42.22 | 0.9648 | 43.55 | 0.9721 |
| Real-ESRGAN foto | 36.53 | 0.9226 | 38.08 | 0.9580 |
| Real-ESRGAN anime | 34.81 | 0.9264 | 36.23 | 0.9530 |

### pexels-sue-hsu-721218065-35911710.jpg (HR 3748x5568, LR 937x1392)

| Metode | PSNR (dB) | SSIM | PSNR-Y (dB) | SSIM-Y |
|---|---|---|---|---|
| Bicubic | 29.80 | 0.8323 | 31.21 | 0.8563 |
| Real-ESRGAN foto | 28.65 | 0.8125 | 30.85 | 0.8604 |
| Real-ESRGAN anime | 26.51 | 0.7757 | 28.76 | 0.8349 |

### pexels-talharesitoglu-34714509.jpg (HR 3776x5664, LR 944x1416)

| Metode | PSNR (dB) | SSIM | PSNR-Y (dB) | SSIM-Y |
|---|---|---|---|---|
| Bicubic | 28.16 | 0.8362 | 29.50 | 0.8600 |
| Real-ESRGAN foto | 25.38 | 0.7917 | 27.37 | 0.8543 |
| Real-ESRGAN anime | 23.72 | 0.7523 | 25.68 | 0.8219 |

## Rata-rata (5 gambar)

| Metode | PSNR (dB) | SSIM | PSNR-Y (dB) | SSIM-Y |
|---|---|---|---|---|
| Bicubic | 33.53 | 0.9003 | 34.85 | 0.9168 |
| Real-ESRGAN foto | 30.33 | 0.8607 | 32.37 | 0.9090 |
| Real-ESRGAN anime | 27.91 | 0.8147 | 29.88 | 0.8881 |
