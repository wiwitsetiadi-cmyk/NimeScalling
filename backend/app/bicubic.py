"""Pembesaran bicubic (metode klasik) sebagai pembanding Real-ESRGAN."""
import cv2


def bicubic(img, skala=4):
    """Besarkan array BGR/BGRA/gray sebesar `skala` dengan interpolasi bicubic."""
    tinggi, lebar = img.shape[:2]
    return cv2.resize(img, (lebar * skala, tinggi * skala), interpolation=cv2.INTER_CUBIC)
