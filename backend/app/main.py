"""Aplikasi FastAPI. Jalankan dari folder backend:
    uvicorn app.main:app
"""
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse

from app.config import load_settings
from app.jobs import AntreanPenuh, Job, JobManager
from app.schemas import HealthResponse, JobResponse
from app.storage import Storage
from app.upscaler import Upscaler
from app.validation import ValidasiGagal, validasi_gambar

# Selisih untuk overhead multipart (boundary dan nama field) pada pengecekan awal
OVERHEAD_UPLOAD = 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = load_settings()

    upscaler = Upscaler(settings)
    upscaler.muat_semua()  # gagal cepat bila bobot model belum diunduh

    manager = JobManager(upscaler, Storage(settings.temp_dir), settings)
    manager.start()

    app.state.settings = settings
    app.state.manager = manager
    yield
    manager.stop()


app = FastAPI(title="AI Image Upscaler", lifespan=lifespan)


def _ke_respons(job: Job) -> JobResponse:
    return JobResponse(
        id=job.id, status=job.status, model=job.model, compare=job.compare,
        input_width=job.input_width, input_height=job.input_height,
        output_width=job.output_width, output_height=job.output_height,
        duration_seconds=job.duration_seconds, error=job.error,
    )


@app.get("/api/health", response_model=HealthResponse)
def health(request: Request):
    s = request.app.state.settings
    return HealthResponse(
        status="ok", device=s.device, use_half=s.use_half, tile=s.tile,
        max_input_side=s.max_input_side, max_upload_mb=s.max_upload_mb,
        max_queue=s.max_queue, queue_length=request.app.state.manager.panjang_antrean,
    )


@app.post("/api/jobs", response_model=JobResponse, status_code=202)
def buat_job(
    request: Request,
    file: UploadFile = File(...),
    model: Literal["foto", "anime"] = Form("foto"),
    compare: bool = Form(True),
):
    settings = request.app.state.settings
    batas = settings.max_upload_mb * 1024 * 1024

    # Tolak lebih awal bila header sudah menyatakan ukuran terlalu besar
    panjang = request.headers.get("content-length")
    if panjang and panjang.isdigit() and int(panjang) > batas + OVERHEAD_UPLOAD:
        raise HTTPException(413, f"File melebihi {settings.max_upload_mb} MB.")

    data = file.file.read(batas + 1)
    if len(data) > batas:
        raise HTTPException(413, f"File melebihi {settings.max_upload_mb} MB.")

    try:
        img = validasi_gambar(data, settings)
    except ValidasiGagal as e:
        raise HTTPException(e.status_code, e.detail)

    try:
        job = request.app.state.manager.submit(img, model, compare)
    except AntreanPenuh:
        raise HTTPException(429, "Antrean penuh, coba lagi beberapa saat.")

    return _ke_respons(job)


@app.get("/api/jobs/{job_id}", response_model=JobResponse)
def status_job(job_id: str, request: Request):
    job = request.app.state.manager.get(job_id)
    if job is None:
        raise HTTPException(404, "Job tidak ditemukan atau sudah kedaluwarsa.")
    return _ke_respons(job)


@app.get("/api/jobs/{job_id}/result")
def hasil_job(job_id: str, request: Request, variant: Literal["ai", "bicubic"] = "ai"):
    manager = request.app.state.manager
    job = manager.get(job_id)
    if job is None:
        raise HTTPException(404, "Job tidak ditemukan atau sudah kedaluwarsa.")
    if job.status == "failed":
        raise HTTPException(409, "Job gagal, tidak ada hasil.")
    if job.status != "done":
        raise HTTPException(409, "Job belum selesai.")
    if variant == "bicubic" and not job.compare:
        raise HTTPException(404, "Varian bicubic tidak dibuat untuk job ini.")

    path = manager.storage.path(job_id, variant)
    if not path.is_file():
        raise HTTPException(404, "File hasil sudah dihapus.")
    return FileResponse(path, media_type="image/png", filename=f"{job_id}_{variant}.png")
