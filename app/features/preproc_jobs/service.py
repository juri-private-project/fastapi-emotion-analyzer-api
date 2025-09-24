from __future__ import annotations

import asyncio
from typing import Any

from .models import JobStatus, PreprocJob
from .repository import create_job as repo_create_job
from .repository import get_job as repo_get_job
from .repository import list_jobs as repo_list_jobs
from .repository import update_job as repo_update_job

# ---------- CRUD Pass-through ----------


async def create_job(dataset_id: str, params: dict[str, Any] | None = None) -> PreprocJob:
    return await repo_create_job(dataset_id, params)


async def get_job(job_id: str) -> PreprocJob | None:
    return await repo_get_job(job_id)


async def list_jobs(status: str | None = None, limit: int = 100) -> list[PreprocJob]:
    return await repo_list_jobs(status=status, limit=limit)


# ---------- Worker Pipeline (Demo) ----------


async def run_job(job_id: str) -> None:
    """
    간단한 데모 파이프라인:
      queued -> running -> done
    예외 발생 시 failed.
    실제 구현에선 MinIO/S3 존재 확인, 파싱/전처리, 산출물 업로드 등을 수행.
    """
    job = await repo_get_job(job_id)
    if not job:
        return

    try:
        await repo_update_job(job_id, {"status": JobStatus.running})

        # step 1: 입력 준비/검증 (데모)
        await asyncio.sleep(0.1)
        input_ok = True

        # step 2: 전처리 (데모)
        await asyncio.sleep(0.2)
        processed_records = 42

        # step 3: 산출물 기록 (데모: S3 key 등)
        await asyncio.sleep(0.1)
        output = {
            "output_key": f"preproc/{job_id}/output.json",
            "meta": {"input_ok": input_ok, "records": processed_records},
        }

        await repo_update_job(job_id, {"status": JobStatus.done, "output": output})
    except Exception as e:  # noqa: BLE001
        await repo_update_job(job_id, {"status": JobStatus.failed, "output": {"error": str(e)}})
