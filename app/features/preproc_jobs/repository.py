from __future__ import annotations

from typing import Any

from tortoise.exceptions import DoesNotExist

from .models import JobStatus, PreprocJob


async def create_job(dataset_id: str, params: dict[str, Any] | None = None) -> PreprocJob:
    return await PreprocJob.create(
        dataset_id=dataset_id, params=params or {}, status=JobStatus.queued
    )


async def get_job(job_id: str) -> PreprocJob | None:
    try:
        return await PreprocJob.get(id=job_id)
    except DoesNotExist:
        return None


async def update_job(job_id: str, fields: dict[str, Any]) -> PreprocJob | None:
    job = await get_job(job_id)
    if not job:
        return None
    await job.update_from_dict(fields).save()
    return job


async def list_jobs(status: str | None = None, limit: int = 100) -> list[PreprocJob]:
    qs = PreprocJob.all()
    if status:
        qs = qs.filter(status=status)
    return await qs.order_by("-created_at").limit(limit)
