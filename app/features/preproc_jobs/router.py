from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.auth import CurrentUser, role_or_scope_guard
from app.features.preproc_jobs.models import PreprocJob
from app.features.preproc_jobs.schemas import JobCreateIn, JobOut
from app.features.preproc_jobs.service import (
    create_job_for_dataset,
    list_jobs_for_owner,
)
from app.features.users.models import UserRole

router = APIRouter(prefix="/preproc-jobs", tags=["preproc-jobs"])

# 권한: admin/manager 또는 스코프 보유 시 쓰기 허용
writer_guard = role_or_scope_guard({UserRole.admin, UserRole.manager}, {"datasets:write"})

# Ruff B008 회피용 Query 싱글턴
PAGE_Q = Query(default=1, ge=1)
PAGE_SIZE_Q = Query(default=20, ge=1, le=100)


def to_out(j: PreprocJob) -> JobOut:
    return JobOut(
        id=str(j.id),
        dataset_id=j.dataset_id,
        status=j.status.value if hasattr(j.status, "value") else str(j.status),
        params=j.params,  # ← ✅ 스키마에 필드가 있어야 함
        output=j.output,
        created_at=j.created_at,
        updated_at=j.updated_at,
    )


@router.post("", response_model=JobOut, dependencies=[Depends(writer_guard)])
async def create_job(user: CurrentUser, body: JobCreateIn):
    j = await create_job_for_dataset(
        user_id=str(user.id),
        dataset_id=body.dataset_id,
        params=body.params,
    )
    return to_out(j)


@router.get("", response_model=list[JobOut])
async def list_jobs(
    user: CurrentUser,
    page: int = PAGE_Q,
    page_size: int = PAGE_SIZE_Q,
):
    items, _total = await list_jobs_for_owner(
        owner_id=str(user.id),
        page=page,
        page_size=page_size,
    )
    return [to_out(j) for j in items]
