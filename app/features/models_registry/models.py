# app/features/models_registry/models.py
from __future__ import annotations

from enum import Enum
from typing import Any
import uuid

from tortoise import fields, models


class ModelStatus(str, Enum):
    active = "active"
    inactive = "inactive"
    shadow = "shadow"


class ModelRecord(models.Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    name = fields.CharField(max_length=100)
    version = fields.CharField(max_length=50)
    artifact_url = fields.CharField(max_length=512)
    status: ModelStatus = fields.CharEnumField(ModelStatus, default=ModelStatus.inactive)
    description = fields.TextField(null=True)

    # ✅ 타입 주석 추가
    tags: dict[str, Any] = fields.JSONField(null=False, default=dict)

    owner_id = fields.CharField(max_length=36, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "models"
        unique_together = (("name", "version"),)
        indexes = (("name", "status"),)
