import { useState } from 'react'

interface Props {
  before: string
  after: string
  width: number
  height: number
}

export default function BeforeAfterSlider({ before, after, width, height }: Props) {
  const [posisi, setPosisi] = useState(50)
  const gambar = 'pointer-events-none absolute inset-0 size-full'

  return (
    <div
      className="relative overflow-hidden rounded-[10px]"
      style={{ aspectRatio: `${width} / ${height}`, width: `min(100%, ${(70 * width) / height}vh)` }}
    >
      {/* Keduanya dipotong berlawanan agar gambar transparan tidak saling tembus */}
      <img src={before} alt="Gambar asli" className={gambar} style={{ clipPath: `inset(0 ${100 - posisi}% 0 0)` }} />
      <img src={after} alt="Hasil AI 4x" className={gambar} style={{ clipPath: `inset(0 0 0 ${posisi}%)` }} />
      <input
        type="range"
        min={0}
        max={100}
        value={posisi}
        onChange={(e) => setPosisi(Number(e.target.value))}
        aria-label="Geser untuk membandingkan asli dan hasil AI"
        className="peer absolute inset-0 m-0 size-full cursor-ew-resize touch-pan-y appearance-none opacity-0 [&::-moz-range-thumb]:w-px [&::-webkit-slider-thumb]:h-full [&::-webkit-slider-thumb]:w-px [&::-webkit-slider-thumb]:appearance-none"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-y-0 w-0.5 -translate-x-1/2 bg-accent-primary peer-focus-visible:w-1.5"
        style={{ left: `${posisi}%` }}
      >
        <span className="absolute top-1/2 left-1/2 flex size-8 -translate-1/2 items-center justify-center rounded-full bg-accent-primary text-on-accent">
          ↔
        </span>
      </div>
    </div>
  )
}
