from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .models import PreprocJob
from .service import create_job, get_job, list_jobs, run_job

router = APIRouter(prefix="/preproc_jobs", tags=["preproc_jobs"])


# ---------- Schemas ----------


class CreateJobIn(BaseModel):
    dataset_id: str = Field(..., description="datasets.id (CHAR(36) 등)")
    params: dict[str, Any] | None = None


class JobOut(BaseModel):
    id: str
    dataset_id: str
    status: str
    output: dict[str, Any] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


def _to_out(job: PreprocJob) -> JobOut:
    return JobOut(
        id=str(job.id),
        dataset_id=job.dataset_id,
        status=str(job.status),
        output=job.output,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


# ---------- Endpoints ----------


@router.post("", response_model=JobOut)
async def create_endpoint(body: CreateJobIn):
    job = await create_job(body.dataset_id, body.params)
    # 간단 워커: 이벤트 루프에서 비동기 백그라운드 실행
    asyncio.create_task(run_job(str(job.id)))
    return _to_out(job)


@router.get("/{job_id}", response_model=JobOut)
async def get_endpoint(job_id: str):
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="not_found")
    return _to_out(job)


@router.get("", response_model=list[JobOut])
async def list_endpoint(
    status: Annotated[str | None, Query(description="queued|running|done|failed")] = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
):
    rows = await list_jobs(status=status, limit=limit)
    return [_to_out(j) for j in rows]
