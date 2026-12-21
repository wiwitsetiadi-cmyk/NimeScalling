import { useEffect, useState } from 'react'
import { getHealth } from '../api/client'
import type { HealthResponse } from '../types/api'

const JEDA_MS = 5000

export interface HealthState {
  health: HealthResponse | null // null bila belum ada data atau server offline
  error: string | null
}

export function useHealth(): HealthState {
  const [state, setState] = useState<HealthState>({ health: null, error: null })

  useEffect(() => {
    const controller = new AbortController()
    let timer: number | undefined

    async function cek() {
      try {
        const health = await getHealth(controller.signal)
        setState({ health, error: null })
      } catch (err) {
        if (controller.signal.aborted) return
        setState({ health: null, error: (err as Error).message })
      }
      // Dijadwalkan setelah selesai, jadi request tidak menumpuk
      if (!controller.signal.aborted) timer = window.setTimeout(cek, JEDA_MS)
    }

    cek()
    return () => {
      controller.abort()
      window.clearTimeout(timer)
    }
  }, [])

  return state
}
