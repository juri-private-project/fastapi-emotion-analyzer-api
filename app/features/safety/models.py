from __future__ import annotations

from typing import Any
import uuid

from tortoise import fields, models


class SafetyEvent(models.Model):
    """
    레드플래그/안전 이벤트 (옵트인 가정)
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    user_id = fields.CharField(max_length=36, index=True)

    severity = fields.CharField(max_length=10)  # low | medium | high
    label = fields.CharField(max_length=50)  # e.g., "self_harm_ideation"
    context: dict[str, Any] | None = fields.JSONField(null=True)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "safety_events"
        indexes = (("user_id", "created_at"), ("severity", "created_at"))
