import Header from './components/Header'
import { useHealth } from './hooks/useHealth'

export default function App() {
  const server = useHealth()

  return (
    <>
      <Header {...server} />
      <main className="p-4 sm:p-8">
        {server.error && <p className="text-status-error">{server.error}</p>}
      </main>
    </>
  )
}
