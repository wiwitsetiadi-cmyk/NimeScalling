import { useState } from 'react'
import Header from './components/Header'
import UpscalePanel from './components/UpscalePanel'
import { useHealth } from './hooks/useHealth'

export default function App() {
  const server = useHealth()
  const [pesan, setPesan] = useState('Unggah gambar di panel kiri untuk memulai upscale 4x.')

  return (
    <>
      <Header {...server} />
      <main className="grid gap-4 p-4 sm:p-8 lg:grid-cols-[360px_1fr]">
        <UpscalePanel
          health={server.health}
          sibuk={false}
          // Sementara: pengiriman job dibuat di Tugas 5
          onSubmit={(g, model, compare) =>
            setPesan(`Siap dikirim: ${g.file.name}, model ${model}, compare ${compare}`)
          }
        />
        <section className="flex min-h-80 flex-col items-center justify-center gap-3 rounded-2xl border border-border-subtle bg-surface p-4 text-center">
          <span aria-hidden="true" className="size-10 rounded-[10px] border-2 border-accent-playful" />
          <p className="text-sm text-secondary">{pesan}</p>
        </section>
      </main>
    </>
  )
}
