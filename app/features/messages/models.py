from __future__ import annotations

from typing import Any
import uuid

from tortoise import fields, models


class MessageRecord(models.Model):
    """
    세션 내 메시지(사용자/AI 발화)
    - 소프트 FK: session_id, user_id 문자열로만 보관
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    session_id = fields.CharField(max_length=36, index=True)
    user_id = fields.CharField(max_length=36, index=True)

    role = fields.CharField(max_length=16)  # 'user' | 'assistant'
    content = fields.TextField()
    meta: dict[str, Any] | None = fields.JSONField(null=True)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "messages"
        indexes = (("session_id", "created_at"), ("user_id", "created_at"))
