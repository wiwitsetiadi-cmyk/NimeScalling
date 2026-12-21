import { useEffect, useRef, useState } from 'react'
import { createJob } from '../api/client'
import { pantauJob } from '../lib/pantau'
import type { GambarDipilih } from '../lib/validasi'
import type { JobResponse, ModelName } from '../types/api'

export interface Kiriman {
  gambar: GambarDipilih
  model: ModelName
  compare: boolean
}

export type JobState =
  | { fase: 'idle' }
  | { fase: 'proses'; kiriman: Kiriman; job: JobResponse | null; mulai: number } // job null = mengunggah
  | { fase: 'selesai'; kiriman: Kiriman; job: JobResponse }
  | { fase: 'ditolak'; pesan: string } // upload tidak diterima
  | { fase: 'gagal'; kiriman: Kiriman; pesan: string } // job sudah diterima, lalu gagal

export function useJob() {
  const [state, setState] = useState<JobState>({ fase: 'idle' })
  const controller = useRef<AbortController | null>(null)

  useEffect(() => () => controller.current?.abort(), [])

  async function kirim(kiriman: Kiriman) {
    controller.current?.abort()
    const ctrl = new AbortController()
    controller.current = ctrl
    const mulai = Date.now()
    setState({ fase: 'proses', kiriman, job: null, mulai })

    let diterima = false
    const perbarui = (job: JobResponse) => {
      if (job.status === 'done') setState({ fase: 'selesai', kiriman, job })
      else if (job.status === 'failed') {
        const pesan = `${job.error ?? 'Pemrosesan gagal.'} Coba lagi atau pakai gambar lebih kecil.`
        setState({ fase: 'gagal', kiriman, pesan })
      } else setState({ fase: 'proses', kiriman, job, mulai })
    }

    try {
      const job = await createJob(kiriman.gambar.file, kiriman.model, kiriman.compare, ctrl.signal)
      diterima = true
      perbarui(job)
      await pantauJob(job.id, ctrl.signal, perbarui)
    } catch (err) {
      if (ctrl.signal.aborted) return
      const pesan = (err as Error).message
      setState(diterima ? { fase: 'gagal', kiriman, pesan } : { fase: 'ditolak', pesan })
    }
  }

  // Dipanggil saat pengguna memilih file lain
  function reset() {
    setState((s) => (s.fase === 'proses' ? s : { fase: 'idle' }))
  }

  return { state, kirim, reset }
}
