import type { HealthResponse } from '../types/api'

export const TIPE_DIIZINKAN = ['image/jpeg', 'image/png', 'image/webp']

export interface GambarDipilih {
  file: File
  width: number
  height: number
}

// Cek awal demi kenyamanan. Penentu akhir tetap validasi di backend.
export function cekBatas(g: GambarDipilih, health: HealthResponse): string | null {
  if (g.file.size > health.max_upload_mb * 1024 * 1024) {
    return `Ukuran file melebihi ${health.max_upload_mb} MB.`
  }
  const sisi = Math.max(g.width, g.height)
  if (sisi > health.max_input_side) {
    return `Sisi terpanjang gambar ${sisi} px melebihi batas ${health.max_input_side} px.`
  }
  return null
}

export async function bacaGambar(file: File): Promise<GambarDipilih> {
  if (file.size === 0) throw new Error('File kosong.')
  if (file.type && !TIPE_DIIZINKAN.includes(file.type)) {
    throw new Error('Format harus JPEG, PNG, atau WebP.')
  }
  const bitmap = await createImageBitmap(file).catch(() => {
    throw new Error('File gambar rusak atau tidak dikenali.')
  })
  const { width, height } = bitmap
  bitmap.close()
  return { file, width, height }
}
