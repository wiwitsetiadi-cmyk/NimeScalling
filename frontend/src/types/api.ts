// Mencerminkan backend/app/schemas.py (bagian upscale)

export type ModelName = 'foto' | 'anime'
export type JobStatus = 'queued' | 'processing' | 'done' | 'failed'
export type Variant = 'ai' | 'bicubic'

export interface HealthResponse {
  status: string
  device: string
  use_half: boolean
  tile: number
  max_input_side: number
  max_upload_mb: number
  max_queue: number
  queue_length: number
}

export interface JobResponse {
  id: string
  status: JobStatus
  model: ModelName
  compare: boolean
  input_width: number
  input_height: number
  output_width: number | null
  output_height: number | null
  duration_seconds: number | null
  error: string | null
}

// Bentuk 422 otomatis dari FastAPI
export interface ValidationIssue {
  loc: (string | number)[]
  msg: string
  type: string
}

// detail berupa teks (dari main.py) atau daftar (validasi FastAPI)
export interface ErrorBody {
  detail?: string | ValidationIssue[]
}
