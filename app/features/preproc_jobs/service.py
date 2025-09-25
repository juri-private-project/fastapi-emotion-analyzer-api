from __future__ import annotations

import asyncio
from typing import Any

from .models import JobStatus, PreprocJob
from .repository import (
    create_job as repo_create,
)
from .repository import (
    get_job as repo_get,
)
from .repository import (
    list_jobs as repo_list,
)
from .repository import (
    update_job as repo_update,
)


async def create_job(dataset_id: str, params: dict[str, Any] | None = None) -> PreprocJob:
    return await repo_create(dataset_id, params)


async def get_job(job_id: str) -> PreprocJob | None:
    return await repo_get(job_id)


async def list_jobs(status: str | None, limit: int = 100) -> list[PreprocJob]:
    return await repo_list(status=status, limit=limit)


async def run_job(job_id: str) -> None:
    job = await repo_get(job_id)
    if not job:
        return
    try:
        await repo_update(job_id, {"status": JobStatus.running})
        # 실제 처리: 파일 확인/파싱/업로드 등
        await asyncio.sleep(0.2)
        meta = {"records": 42, "note": "demo pipeline"}
        output = {"output_key": f"preproc/{job_id}/output.json", "meta": meta}
        await repo_update(job_id, {"status": JobStatus.done, "output": output})
    except Exception as e:  # noqa: BLE001
        await repo_update(job_id, {"status": JobStatus.failed, "output": {"error": str(e)}})
