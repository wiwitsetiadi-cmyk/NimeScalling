import { useEffect, useRef, useState } from 'react'
import type { JobState, Kiriman } from '../hooks/useJob'
import Hasil from './Hasil'

function Berjalan({ mulai }: { mulai: number }) {
  const [sekarang, setSekarang] = useState(mulai)

  useEffect(() => {
    const timer = window.setInterval(() => setSekarang(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [])

  return <p className="text-sm tabular-nums">{Math.max(0, Math.floor((sekarang - mulai) / 1000))} detik</p>
}

interface Props {
  state: JobState
  onCobaLagi: (kiriman: Kiriman) => void
  onBaru: () => void
}

export default function Kanvas({ state, onCobaLagi, onBaru }: Props) {
  const bagian = useRef<HTMLElement>(null)

  // Di HP, kanvas ada di bawah form: gulir supaya proses terlihat
  useEffect(() => {
    if (state.fase === 'proses') bagian.current?.scrollIntoView({ block: 'nearest' })
  }, [state.fase])

  return (
    <section
      ref={bagian}
      aria-live="polite"
      className="flex min-h-96 min-w-0 flex-col items-center justify-center gap-3 rounded-2xl border border-border-subtle bg-surface p-6 text-center"
    >
      {(state.fase === 'idle' || state.fase === 'ditolak') && (
        <>
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="size-14 text-border-strong">
            <rect x="3" y="3" width="18" height="18" rx="2" />
            <circle cx="9" cy="9" r="2" />
            <path d="m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21" />
          </svg>
          <p className="font-medium">Unggah gambar untuk memulai upscale 4x</p>
          <p className="max-w-xs text-sm text-secondary">
            Mendukung JPEG, PNG, dan WebP. Hasilnya bisa dibandingkan dengan slider sebelum/sesudah.
          </p>
        </>
      )}

      {state.fase === 'proses' && (
        <>
          <span
            aria-hidden="true"
            className="size-10 animate-spin rounded-full border-4 border-border-subtle border-t-accent-primary motion-reduce:animate-none"
          />
          <p className="rounded-full bg-elevated px-3 py-1 text-xs font-bold uppercase">
            {state.job === null ? 'Mengunggah' : state.job.status === 'queued' ? 'Queued' : 'Processing'}
          </p>
          <p className="text-sm text-secondary">Model: {state.kiriman.model}</p>
          {/* Timer di luar pengumuman pembaca layar */}
          <div aria-live="off">
            <Berjalan key={state.mulai} mulai={state.mulai} />
          </div>
        </>
      )}

      {state.fase === 'selesai' && (
        <Hasil key={state.job.id} job={state.job} kiriman={state.kiriman} onBaru={onBaru} />
      )}

      {state.fase === 'gagal' && (
        <>
          <p role="alert" className="text-sm text-status-error">{state.pesan}</p>
          <button
            type="button"
            onClick={() => onCobaLagi(state.kiriman)}
            className="cursor-pointer rounded-[10px] bg-accent-primary px-4 py-2 font-bold text-on-accent hover:bg-accent-primary-hover focus-visible:outline-2 focus-visible:outline-primary"
          >
            Coba Lagi
          </button>
        </>
      )}
    </section>
  )
}