from __future__ import annotations

from typing import Any
import uuid

from tortoise import fields, models


class Dataset(models.Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    name = fields.CharField(max_length=120)
    version = fields.CharField(max_length=50)
    storage_url = fields.CharField(max_length=512)
    size_bytes = fields.BigIntField(null=True)
    description = fields.TextField(null=True)
    stats: dict[str, Any] = fields.JSONField(null=False, default=dict)
    owner_id = fields.CharField(max_length=36, index=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "datasets"
        unique_together = (("name", "version"),)
        indexes = (("owner_id", "created_at"), ("name", "created_at"))
