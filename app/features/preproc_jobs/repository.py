from __future__ import annotations

from typing import Any, Unpack

from tortoise.queryset import QuerySet
from typing_extensions import TypedDict

from .models import JobStatus, PreprocJob


# ── 생성 페이로드 ─────────────────────────────────────────────────
class JobCreateData(TypedDict):
    dataset_id: str
    params: dict[str, Any]


async def create_job(**data: Unpack[JobCreateData]) -> PreprocJob:
    return await PreprocJob.create(**data)


# ── 단건 조회 ────────────────────────────────────────────────────
async def get_job_by_id(job_id: str) -> PreprocJob | None:
    return await PreprocJob.get_or_none(id=job_id)


# ── 상태/결과 갱신 ───────────────────────────────────────────────
async def update_job_status_output(
    job_id: str, *, status: JobStatus, output: dict[str, Any] | None
) -> bool:
    updated = await PreprocJob.filter(id=job_id).update(status=status, output=output)
    return updated > 0


# ── 목록(데이터셋 id 리스트 기준) ─────────────────────────────────
async def list_jobs_by_dataset_ids(
    dataset_ids: list[str],
    *,
    status: JobStatus | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[PreprocJob], int]:
    qs: QuerySet[PreprocJob] = PreprocJob.all().order_by("-created_at")
    if dataset_ids:
        qs = qs.filter(dataset_id__in=dataset_ids)
    else:
        # 소유 데이터셋이 없으면 결과 0
        return [], 0
    if status is not None:
        qs = qs.filter(status=status)
    total = await qs.count()
    rows = await qs.offset((page - 1) * page_size).limit(page_size)
    return list(rows), total


# ── 과거 명칭 호환용(있다면 사용) ────────────────────────────────
#  다른 코드가 repo.list_jobs_by_owner(...)를 부른다면,
#  호출부에서 owner_id → dataset_ids 변환이 필요하므로
#  실제 사용은 service.list_jobs_for_owner를 권장.
#  여기서는 명시적으로 NotImplementedError를 던져 오용을 막는다.
async def list_jobs_by_owner(
    owner_id: str,
    status: JobStatus | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[PreprocJob], int]:
    """
    ⛔ 레포지토리에서는 owner_id를 직접 받지 않습니다.
    서비스 계층의 list_jobs_for_owner()를 사용하세요.
    """
    raise NotImplementedError(
        "Use service.list_jobs_for_owner(owner_id=..., ...) instead. "
        "Repository expects dataset_ids; join is handled in service."
    )
