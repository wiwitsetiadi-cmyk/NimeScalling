"""Bentuk respons API."""
from typing import Literal, Optional

from pydantic import BaseModel


class JobResponse(BaseModel):
    id: str
    status: Literal["queued", "processing", "done", "failed"]
    model: Literal["foto", "anime"]
    compare: bool
    input_width: int
    input_height: int
    output_width: Optional[int] = None
    output_height: Optional[int] = None
    duration_seconds: Optional[float] = None
    error: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    device: str
    use_half: bool
    tile: int
    max_input_side: int
    max_upload_mb: int
    max_queue: int
    queue_length: int


class MetricSet(BaseModel):
    psnr: Optional[float]  # null bila kedua gambar identik (PSNR tak hingga)
    ssim: float
    psnr_y: Optional[float]
    ssim_y: float


class EvaluateResult(BaseModel):
    hr_width: int
    hr_height: int
    lr_width: int
    lr_height: int
    metrics: dict[str, MetricSet]  # kunci: bicubic, ai_foto, ai_anime


class EvaluateResponse(BaseModel):
    id: str
    status: Literal["queued", "processing", "done", "failed"]
    models: list[Literal["foto", "anime"]]
    input_width: int
    input_height: int
    duration_seconds: Optional[float] = None
    error: Optional[str] = None
    result: Optional[EvaluateResult] = None
