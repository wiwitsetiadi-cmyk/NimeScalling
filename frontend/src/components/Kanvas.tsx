import { useEffect, useState } from 'react'
import type { JobState, Kiriman } from '../hooks/useJob'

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
}

export default function Kanvas({ state, onCobaLagi }: Props) {
  return (
    <section
      aria-live="polite"
      className="flex min-h-80 flex-col items-center justify-center gap-3 rounded-2xl border border-border-subtle bg-surface p-4 text-center"
    >
      {(state.fase === 'idle' || state.fase === 'ditolak') && (
        <>
          <span aria-hidden="true" className="size-10 rounded-[10px] border-2 border-accent-playful" />
          <p className="text-sm text-secondary">
            Unggah gambar di panel kiri untuk memulai upscale 4x.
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
        <>
          <p className="font-semibold text-status-success">Selesai</p>
          <p className="text-sm text-secondary">
            {state.job.input_width}×{state.job.input_height} → {state.job.output_width}×
            {state.job.output_height} · {state.job.model} · {state.job.duration_seconds} detik
          </p>
        </>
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
