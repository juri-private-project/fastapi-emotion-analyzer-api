from __future__ import annotations

from typing import Any

from tortoise.exceptions import DoesNotExist

from .models import JobStatus, PreprocJob


async def create_job(dataset_id: str, params: dict[str, Any] | None = None) -> PreprocJob:
    """
    새 전처리 잡 생성 (queued)
    """
    job = await PreprocJob.create(
        dataset_id=dataset_id,
        params=params or {},
        status=JobStatus.queued,
    )
    return job


async def get_job(job_id: str) -> PreprocJob | None:
    """
    단일 잡 조회 (없으면 None)
    """
    try:
        job = await PreprocJob.get(id=job_id)
    except DoesNotExist:
        return None
    return job


async def update_job(job_id: str, fields: dict[str, Any]) -> PreprocJob | None:
    """
    부분 업데이트 후 최신 엔티티 반환
    """
    job = await get_job(job_id)
    if not job:
        return None
    await job.update_from_dict(fields).save()
    return job


async def list_jobs(status: str | None = None, limit: int = 100) -> list[PreprocJob]:
    """
    상태/최신순 목록
    """
    qs = PreprocJob.all()
    if status:
        qs = qs.filter(status=status)
    rows: list[PreprocJob] = await qs.order_by("-created_at").limit(limit)
    return rows
