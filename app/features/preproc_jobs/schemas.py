from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.features.preproc_jobs.models import JobStatus


class JobCreateIn(BaseModel):
    dataset_id: str
    params: dict[str, Any] | None = None


class JobOut(BaseModel):
    id: str
    dataset_id: str
    status: JobStatus | str
    params: dict[str, Any] | None = None
    output: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime
