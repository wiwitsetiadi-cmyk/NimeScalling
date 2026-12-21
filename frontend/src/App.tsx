import { useEffect, useState } from 'react'
import { getHealth } from './api/client'

export default function App() {
  const [info, setInfo] = useState('Menghubungi server...')

  useEffect(() => {
    getHealth()
      .then((data) => setInfo(JSON.stringify(data, null, 2)))
      .catch((e: Error) => setInfo(e.message))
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