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
      className={`flex cursor-pointer flex-col items-center gap-2 rounded-2xl border border-dashed p-4 text-center focus-within:outline-2 focus-within:outline-accent-primary ${
        diAtas ? 'border-accent-primary bg-elevated' : 'border-border-subtle hover:bg-elevated'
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
        <span className="py-4 text-sm font-medium">Klik atau seret gambar ke sini</span>
      )}
      <span className="text-xs text-secondary">{batas}</span>
    </label>
  )
}
