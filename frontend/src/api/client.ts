import type { ErrorBody, HealthResponse, JobResponse, ModelName, Variant } from '../types/api'

export class ApiError extends Error {
  status: number // 0 = server tidak terjangkau

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

const OFFLINE = 'Server belum bisa dihubungi, mungkin masih memuat model.'

async function pesanError(res: Response): Promise<string> {
  const body = (await res.json().catch(() => null)) as ErrorBody | null
  const detail = body?.detail

  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`).join('; ')
  }
  // Tanpa detail: biasanya proxy saat backend mati
  if (res.status >= 500) return OFFLINE
  return `Permintaan gagal (kode ${res.status}).`
}

async function request(url: string, init?: RequestInit): Promise<Response> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch (err) {
    if (init?.signal?.aborted) throw err // dibatalkan sendiri, bukan error
    throw new ApiError(0, OFFLINE)
  }
  if (!res.ok) throw new ApiError(res.status, await pesanError(res))
  return res
}

export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const res = await request('/api/health', { signal })
  return res.json()
}

export async function createJob(
  file: File,
  model: ModelName,
  compare: boolean,
  signal?: AbortSignal,
): Promise<JobResponse> {
  const form = new FormData()
  form.append('file', file)
  form.append('model', model)
  form.append('compare', String(compare))

  // Content-Type sengaja tidak diisi, browser menambahkan boundary sendiri
  const res = await request('/api/jobs', { method: 'POST', body: form, signal })
  return res.json()
}

export async function getJob(id: string, signal?: AbortSignal): Promise<JobResponse> {
  const res = await request(`/api/jobs/${encodeURIComponent(id)}`, { signal })
  return res.json()
}

export async function getResult(id: string, variant: Variant, signal?: AbortSignal): Promise<Blob> {
  const res = await request(`/api/jobs/${encodeURIComponent(id)}/result?variant=${variant}`, { signal })
  return res.blob()
}
