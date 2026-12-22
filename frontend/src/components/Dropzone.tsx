import { useEffect, useRef, useState } from 'react'
import { TIPE_DIIZINKAN, type GambarDipilih } from '../lib/validasi'

interface Props {
  gambar: GambarDipilih | null
  batas: string
  disabled: boolean
  onPilih: (file: File) => void
}

export default function Dropzone({ gambar, batas, disabled, onPilih }: Props) {
  const [diAtas, setDiAtas] = useState(false)
  const thumbnail = useRef<HTMLImageElement>(null)

  useEffect(() => {
    if (!gambar || !thumbnail.current) return
    const url = URL.createObjectURL(gambar.file)
    thumbnail.current.src = url
    return () => URL.revokeObjectURL(url)
  }, [gambar])

  return (
    <label
      onDragOver={(e) => {
        e.preventDefault()
        if (!disabled) setDiAtas(true)
      }}
      onDragLeave={() => setDiAtas(false)}
      onDrop={(e) => {
        e.preventDefault()
        setDiAtas(false)
        const file = e.dataTransfer.files[0]
        if (file && !disabled) onPilih(file)
      }}
      className={`flex cursor-pointer flex-col items-center gap-2 rounded-2xl border-2 border-dashed p-6 text-center transition-colors focus-within:outline-2 focus-within:outline-accent-primary ${
        diAtas ? 'border-accent-primary bg-elevated' : 'border-border-strong hover:border-secondary hover:bg-elevated/50'
      }`}
    >
      <input
        type="file"
        accept={TIPE_DIIZINKAN.join(',')}
        disabled={disabled}
        className="sr-only"
        onChange={(e) => {
          const file = e.target.files?.[0]
          if (file) onPilih(file)
          e.target.value = '' // supaya file yang sama bisa dipilih lagi
        }}
      />
      {gambar ? (
        <>
          <img ref={thumbnail} alt="" className="max-h-32 rounded-[10px]" />
          <span className="max-w-full truncate text-sm font-medium">{gambar.file.name}</span>
          <span className="text-xs text-secondary">
            {gambar.width}×{gambar.height} px · {(gambar.file.size / 1024 / 1024).toFixed(2)} MB
          </span>
        </>
      ) : (
        <>
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="size-10 text-secondary">
            <path d="M4 14.9A7 7 0 1 1 15.7 8h1.8a4.5 4.5 0 0 1 2.5 8.2" />
            <path d="M12 12v9" />
            <path d="m16 16-4-4-4 4" />
          </svg>
          <span className="text-sm font-medium">Klik atau seret gambar ke sini</span>
        </>
      )}
      <span className="mt-1 text-xs text-secondary">{batas}</span>
    </label>
  )
}