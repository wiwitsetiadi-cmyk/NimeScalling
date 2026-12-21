import { useEffect, useState } from 'react'
import Header from './components/Header'
import Kanvas from './components/Kanvas'
import UpscalePanel from './components/UpscalePanel'
import { useHealth } from './hooks/useHealth'
import { useJob } from './hooks/useJob'

export default function App() {
  const server = useHealth()
  const { state, kirim, reset } = useJob()
  const [putaran, setPutaran] = useState(0)

  // File yang jatuh di luar dropzone jangan sampai dibuka browser (hasil bisa hilang)
  useEffect(() => {
    const cegah = (e: DragEvent) => e.preventDefault()
    window.addEventListener('dragover', cegah)
    window.addEventListener('drop', cegah)
    return () => {
      window.removeEventListener('dragover', cegah)
      window.removeEventListener('drop', cegah)
    }
  }, [])

  return (
    <>
      <Header {...server} />
      <main className="grid gap-4 p-4 sm:p-8 lg:grid-cols-[360px_1fr]">
        <UpscalePanel
          health={server.health}
          errorServer={server.error}
          sibuk={state.fase === 'proses'}
          putaran={putaran}
          errorKirim={state.fase === 'ditolak' ? state.pesan : null}
          onGantiFile={reset}
          onSubmit={(gambar, model, compare) => kirim({ gambar, model, compare })}
        />
        <Kanvas
          state={state}
          onCobaLagi={kirim}
          onBaru={() => {
            reset()
            setPutaran((n) => n + 1)
          }}
        />
      </main>
    </>
  )
}
