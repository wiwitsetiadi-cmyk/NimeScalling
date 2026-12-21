import { useEffect, useState } from 'react'

export default function App() {
  const [info, setInfo] = useState('Menghubungi server...')

  useEffect(() => {
    fetch('/api/health')
      .then((r) => {
        if (!r.ok) throw new Error()
        return r.json()
      })
      .then((data) => setInfo(JSON.stringify(data, null, 2)))
      .catch(() => setInfo('Server belum bisa dihubungi, mungkin masih memuat model.'))
  }, [])

  return (
    <main className="p-8">
      <h1 className="text-3xl font-bold text-accent-primary">NimeScalling</h1>
      <pre className="mt-4 rounded-2xl border border-border-subtle bg-surface p-4 text-secondary">
        {info}
      </pre>
    </main>
  )
}