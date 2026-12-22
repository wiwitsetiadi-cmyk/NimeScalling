import { useRef, useState } from 'react'
import { bacaGambar, cekBatas, type GambarDipilih } from '../lib/validasi'
import type { HealthResponse, ModelName } from '../types/api'
import Dropzone from './Dropzone'

interface Props {
  health: HealthResponse | null
  sibuk: boolean
  errorServer: string | null
  putaran: number // naik saat "Proses Gambar Baru"
  errorKirim: string | null
  onGantiFile: () => void
  onSubmit: (gambar: GambarDipilih, model: ModelName, compare: boolean) => void
}

export default function UpscalePanel({ health, sibuk, errorServer, putaran, errorKirim, onGantiFile, onSubmit }: Props) {
  const [gambar, setGambar] = useState<GambarDipilih | null>(null)
  const [errorBaca, setErrorBaca] = useState<string | null>(null)
  const [model, setModel] = useState<ModelName>('foto')
  const [compare, setCompare] = useState(true)
  const urutan = useRef(0)
  const [putaranLama, setPutaranLama] = useState(putaran)

  if (putaran !== putaranLama) {
    setPutaranLama(putaran)
    setGambar(null)
    setErrorBaca(null)
  }

  async function pilih(file: File) {
    onGantiFile()
    const nomor = ++urutan.current
    try {
      const hasil = await bacaGambar(file)
      if (nomor !== urutan.current) return // sudah ada pilihan yang lebih baru
      setGambar(hasil)
      setErrorBaca(null)
    } catch (err) {
      if (nomor !== urutan.current) return
      setGambar(null)
      setErrorBaca((err as Error).message)
    }
  }

  // Dihitung ulang tiap render, jadi ikut batas server terbaru
  const error = errorBaca ?? (gambar && health ? cekBatas(gambar, health) : null)
  const pesanError = error ?? errorKirim
  const penuh = health !== null && health.queue_length >= health.max_queue

  let alasan: string | null = null
  if (!health) alasan = errorServer ?? 'Menunggu server.'
  else if (penuh) alasan = 'Antrean penuh, coba lagi sebentar.'

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        if (gambar && !error && !alasan && !sibuk) onSubmit(gambar, model, compare)
      }}
      className="rounded-2xl border border-border-subtle bg-surface p-6"
    >
      <fieldset disabled={sibuk} className="flex flex-col gap-4 disabled:opacity-60">
        <Dropzone
          gambar={gambar}
          disabled={sibuk}
          onPilih={pilih}
          batas={
            health
              ? `Maks. ${health.max_upload_mb} MB • Sisi maks. ${health.max_input_side} px`
              : 'Batas tampil setelah server terhubung.'
          }
        />

        <div>
          <p className="mb-2 text-sm font-medium">Model</p>
          <div className="grid grid-cols-2 gap-1 rounded-[10px] border border-border-subtle p-1">
            {(['foto', 'anime'] as const).map((m) => (
              <label
                key={m}
                className="cursor-pointer rounded-lg py-2 text-center text-sm font-medium capitalize has-checked:bg-accent-primary has-checked:text-on-accent has-focus-visible:outline-2 has-focus-visible:outline-primary"
              >
                <input
                  type="radio"
                  name="model"
                  value={m}
                  checked={model === m}
                  onChange={() => setModel(m)}
                  className="sr-only"
                />
                {m}
              </label>
            ))}
          </div>
          <p className="mt-1 text-xs text-secondary">
            Foto untuk potret/realistis, Anime untuk ilustrasi/2D.
          </p>
        </div>

        <p className="text-sm">
          <span className="rounded-full border border-border-subtle bg-elevated px-2.5 py-1 text-xs font-medium text-secondary">
            Skala output: 4x (tetap)
          </span>
        </p>

        <div>
          <label className="flex cursor-pointer items-center justify-between gap-3 text-sm font-medium">
            Sertakan pembanding Bicubic
            <input
              type="checkbox"
              role="switch"
              checked={compare}
              onChange={(e) => setCompare(e.target.checked)}
              className="size-5 accent-accent-primary"
            />
          </label>
          <p className="mt-1 text-xs text-secondary">
            Memungkinkan unduh varian Bicubic selain hasil AI.
          </p>
        </div>

        {pesanError && (
          <p role="alert" className="rounded-[10px] border border-status-error p-3 text-sm text-status-error">
            {pesanError}
          </p>
        )}

        <button
          type="submit"
          disabled={!gambar || !!error || !!alasan}
          className="cursor-pointer rounded-[10px] bg-accent-primary py-3 font-bold text-on-accent enabled:hover:bg-accent-primary-hover focus-visible:outline-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:bg-slate-800 disabled:text-slate-400"
        >
          Mulai Upscale
        </button>
        {alasan && <p className="text-xs text-secondary">{alasan}</p>}
      </fieldset>
    </form>
  )
}