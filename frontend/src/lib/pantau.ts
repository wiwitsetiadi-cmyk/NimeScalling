import { ApiError, getJob } from '../api/client'
import type { JobResponse } from '../types/api'

const MAKS_GAGAL = 15 // kegagalan beruntun sebelum menyerah

const tunggu = (ms: number) => new Promise((r) => setTimeout(r, ms))

// Polling sampai job done/failed. Berhenti diam-diam bila signal dibatalkan.
export async function pantauJob(
  id: string,
  signal: AbortSignal,
  onUpdate: (job: JobResponse) => void,
  jedaMs = 1000,
): Promise<void> {
  let gagal = 0
  while (!signal.aborted) {
    await tunggu(jedaMs)
    if (signal.aborted) return
    try {
      const job = await getJob(id, signal)
      gagal = 0
      onUpdate(job)
      if (job.status === 'done' || job.status === 'failed') return
    } catch (err) {
      if (signal.aborted) return
      if (err instanceof ApiError && err.status === 404) {
        throw new Error('Job hilang. Server mungkin dimulai ulang, kirim gambarnya lagi.')
      }
      if (++gagal >= MAKS_GAGAL) throw err
    }
  }
}
