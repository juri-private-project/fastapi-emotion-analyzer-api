from __future__ import annotations

from enum import Enum
from typing import Any
import uuid

from tortoise import fields, models


class JobStatus(str, Enum):
    queued = "queued"
    running = "running"
    done = "done"
    failed = "failed"


class PreprocJob(models.Model):
    """
    전처리 잡 (preproc_jobs)
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)

    dataset_id = fields.CharField(max_length=36, index=True)

    status: JobStatus = fields.CharEnumField(JobStatus, default=JobStatus.queued)

    # JSONField만 명시적 타입 주석
    params: dict[str, Any] | None = fields.JSONField(null=True)
    output: dict[str, Any] | None = fields.JSONField(null=True)

    # progress 필요하면 주석 해제
    # progress: Optional[str] = fields.CharField(max_length=16, null=True)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "preproc_jobs"
        indexes = (
            ("dataset_id", "created_at"),
            ("status", "created_at"),
        )
