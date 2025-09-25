from __future__ import annotations

from datetime import datetime
from typing import Any

from .models import MessageRecord


async def create_message(
    *, user_id: str, session_id: str, role: str, content: str, meta: dict[str, Any] | None
) -> MessageRecord:
    return await MessageRecord.create(
        session_id=session_id, user_id=user_id, role=role, content=content, meta=meta or {}
    )


async def list_by_session(
    *, user_id: str, session_id: str, after: datetime | None, limit: int = 200
) -> list[MessageRecord]:
    qs = MessageRecord.filter(session_id=session_id, user_id=user_id)
    if after:
        qs = qs.filter(created_at__gt=after)
    return await qs.order_by("created_at").limit(limit)
