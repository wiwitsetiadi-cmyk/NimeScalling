import { useEffect, useState } from 'react'
import { getResult } from '../api/client'
import type { Kiriman } from '../hooks/useJob'
import type { JobResponse } from '../types/api'
import BeforeAfterSlider from './BeforeAfterSlider'

interface Props {
  job: JobResponse
  kiriman: Kiriman
  onBaru: () => void
}

interface Url {
  asli: string
  ai: string
  bicubic: string | null
}

const tombol = 'cursor-pointer rounded-[10px] px-4 py-2 font-bold focus-visible:outline-2 focus-visible:outline-primary'

export default function Hasil({ job, kiriman, onBaru }: Props) {
  const [url, setUrl] = useState<Url | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [percobaan, setPercobaan] = useState(0)

  // Ambil hasil sekali sebagai Blob, supaya tetap bisa diunduh setelah job kedaluwarsa
  useEffect(() => {
    const ctrl = new AbortController()
    const dibuat: string[] = []
    const buat = (blob: Blob) => {
      const u = URL.createObjectURL(blob)
      dibuat.push(u)
      return u
    }

    Promise.all([
      getResult(job.id, 'ai', ctrl.signal),
      job.compare ? getResult(job.id, 'bicubic', ctrl.signal) : null,
    ])
      .then(([ai, bicubic]) => {
        if (ctrl.signal.aborted) return
        setUrl({ asli: buat(kiriman.gambar.file), ai: buat(ai), bicubic: bicubic && buat(bicubic) })
      })
      .catch((err: Error) => {
        if (!ctrl.signal.aborted) setError(err.message)
      })

    return () => {
      ctrl.abort()
      dibuat.forEach((u) => URL.revokeObjectURL(u))
    }
  }, [job, kiriman, percobaan])

  const nama = kiriman.gambar.file.name.replace(/\.[^.]+$/, '')

  return (
    <>
      {error ? (
        <>
          <p role="alert" className="text-sm text-status-error">{error}</p>
          <button type="button" className={`${tombol} border border-border-subtle`} onClick={() => { setError(null); setPercobaan((n) => n + 1) }}>
            Ambil Ulang Hasil
          </button>
        </>
      ) : url ? (
        <BeforeAfterSlider before={url.asli} after={url.ai} width={job.input_width} height={job.input_height} />
      ) : (
        <p className="text-sm text-secondary">Memuat hasil...</p>
      )}

      <p className="text-sm text-secondary">
        Kiri: asli · Kanan: AI 4x
        <br />
        {job.input_width}×{job.input_height} → {job.output_width}×{job.output_height} · {job.model} ·{' '}
        {job.duration_seconds} detik
      </p>

      <div className="flex flex-wrap justify-center gap-2">
        {url && !error && (
          <a href={url.ai} download={`${nama}_ai_4x.png`} className={`${tombol} bg-accent-primary text-on-accent hover:bg-accent-primary-hover`}>
            Unduh Hasil AI
          </a>
        )}
        {url?.bicubic && !error && (
          <a href={url.bicubic} download={`${nama}_bicubic_4x.png`} className={`${tombol} border border-accent-primary text-accent-primary hover:bg-elevated`}>
            Unduh Bicubic
          </a>
        )}
        <button type="button" onClick={onBaru} className={`${tombol} text-secondary hover:text-primary`}>
          Proses Gambar Baru
        </button>
      </div>
    </>
  )
}
