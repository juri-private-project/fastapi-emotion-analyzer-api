from __future__ import annotations

from typing import Any
import uuid

from tortoise import fields, models


class InsightRecord(models.Model):
    """
    감정/주제 분석 결과
    - source: 'message' | 'journal'
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    user_id = fields.CharField(max_length=36, index=True)

    source = fields.CharField(max_length=16)  # message | journal
    source_id = fields.CharField(max_length=36)

    sentiment = fields.CharField(max_length=20, null=True)  # very_negative ~ very_positive
    topics: dict[str, float] = fields.JSONField(null=False, default=dict)  # {"work":0.8,...}
    triggers: dict[str, Any] | None = fields.JSONField(null=True)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "insights"
        indexes = (("user_id", "created_at"),)
