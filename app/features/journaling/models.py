from __future__ import annotations

from typing import Any
import uuid

from tortoise import fields, models


class JournalEntry(models.Model):
    """
    비밀 일기
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    user_id = fields.CharField(max_length=36, index=True)

    title = fields.CharField(max_length=200, null=True)
    body = fields.TextField()
    tags: dict[str, Any] = fields.JSONField(null=False, default=dict)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "journal_entries"
        indexes = (("user_id", "created_at"),)
