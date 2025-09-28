from __future__ import annotations

import uuid

from tortoise import fields, models


class SafetyRule(models.Model):
    """
    안전 규칙: 간단 키/패턴/액션
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    key = fields.CharField(max_length=64, null=False)  # 예: "self_harm", "violence"
    pattern = fields.TextField(null=False)  # 정규식/키워드
    action = fields.CharField(max_length=32, null=False)  # "block" | "warn" | "review" 등
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "safety_rules"
        indexes = (("key", "created_at"),)
