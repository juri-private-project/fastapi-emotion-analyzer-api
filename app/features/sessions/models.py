from __future__ import annotations

import uuid

from tortoise import fields, models

from app.features.sessions.schemas import Mood


# 대화 세션(감정 쓰레기통 대화방)
class ConversationSession(models.Model):
    """
    감정 대화 세션
    - FK 없이 user_id만 저장(소프트 FK)
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    user_id = fields.CharField(max_length=36, index=True)

    title = fields.CharField(max_length=120, null=True)
    mood = fields.CharEnumField(Mood, max_length=20, null=True)
    started_at = fields.DatetimeField(auto_now_add=True)
    closed_at = fields.DatetimeField(null=True)

    class Meta:
        table = "empathy_sessions"
        indexes = (("user_id", "started_at"),)
