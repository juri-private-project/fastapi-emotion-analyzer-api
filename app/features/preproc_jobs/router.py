from __future__ import annotations

import asyncio
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.features.preproc_jobs.models import PreprocJob

from .schemas import JobCreateIn, JobOut
from .service import create_job, get_job, list_jobs, run_job

router = APIRouter(prefix="/preproc_jobs", tags=["preproc_jobs"])


def to_out(j: PreprocJob) -> JobOut:
    return JobOut(
        id=str(j.id),
        dataset_id=j.dataset_id,
        status=str(j.status),
        output=j.output,
        created_at=j.created_at,
        updated_at=j.updated_at,
    )


@router.post("", response_model=JobOut)
async def create_endpoint(body: JobCreateIn):
    job = await create_job(body.dataset_id, body.params)
    asyncio.create_task(run_job(str(job.id)))
    return to_out(job)


@router.get("/{job_id}", response_model=JobOut)
async def get_endpoint(job_id: str):
    job = await get_job(job_id)
    if not job:
        raise HTTPException(404, "not_found")
    return to_out(job)


@router.get("", response_model=list[JobOut])
async def list_endpoint(
    status: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
):
    rows = await list_jobs(status=status, limit=limit)
    return [to_out(j) for j in rows]
