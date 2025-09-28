from __future__ import annotations

from typing import Any

from app.features.datasets.models import Dataset

from . import repository as repo
from .models import JobStatus, PreprocJob


# ─────────────────────────────────────────────────────────────
# 생성
# ─────────────────────────────────────────────────────────────
async def create_job_for_dataset(
    *, user_id: str, dataset_id: str, params: dict[str, Any] | None = None
) -> PreprocJob:
    """
    전처리 잡 생성.
    - user_id는 감사/권한용으로 받지만, 현재 스키마엔 저장 필드가 없으므로
      로깅/감사 로그에만 활용(필요 시 models에 owner_id 추가 가능).
    """
    return await repo.create_job(dataset_id=dataset_id, params=params or {})


# ─────────────────────────────────────────────────────────────
# 조회(소유자 기준)
#  - preproc_jobs.dataset_id 는 FK가 아니므로,
#    먼저 Dataset에서 owner_id로 소유 데이터셋 id들을 조회한 뒤
#    그 id 목록으로 preproc_jobs를 필터링한다.
# ─────────────────────────────────────────────────────────────
async def list_jobs_for_owner(
    *,
    owner_id: str,
    status: JobStatus | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[PreprocJob], int]:
    # flat=True 대신 튜플 결과를 안전하게 평탄화
    rows = await Dataset.filter(owner_id=owner_id).values_list("id")  # list[tuple[str]]
    dataset_ids: list[str] = [r[0] for r in rows]
    if not dataset_ids:
        return [], 0
    return await repo.list_jobs_by_dataset_ids(
        dataset_ids=dataset_ids, status=status, page=page, page_size=page_size
    )


# ── 과거 호출 호환용 별칭(있으면 사용, 없으면 무시) ───────────────
#  다른 모듈이 실수로 service.list_jobs_by_owner를 호출하던 경우 대비
async def list_jobs_by_owner(
    *, owner_id: str, status: JobStatus | None = None, page: int = 1, page_size: int = 20
) -> tuple[list[PreprocJob], int]:
    return await list_jobs_for_owner(
        owner_id=owner_id, status=status, page=page, page_size=page_size
    )


# ─────────────────────────────────────────────────────────────
# 단건/상태 갱신 유틸(옵션)
# ─────────────────────────────────────────────────────────────
async def get_job(job_id: str) -> PreprocJob | None:
    return await repo.get_job_by_id(job_id)


async def mark_running(job_id: str) -> bool:
    return await repo.update_job_status_output(job_id, status=JobStatus.running, output=None)


async def mark_done(job_id: str, output: dict[str, Any]) -> bool:
    return await repo.update_job_status_output(job_id, status=JobStatus.done, output=output)


async def mark_failed(job_id: str, error: str) -> bool:
    return await repo.update_job_status_output(
        job_id, status=JobStatus.failed, output={"error": error}
    )
