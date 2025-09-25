from __future__ import annotations

from datetime import datetime

from tortoise.expressions import Q

from .models import SessionRecord


async def create_session(*, user_id: str, title: str | None, mood: str | None) -> SessionRecord:
    return await SessionRecord.create(user_id=user_id, title=title, mood=mood)


async def get_session(*, user_id: str, session_id: str) -> SessionRecord | None:
    return await SessionRecord.get_or_none(id=session_id, user_id=user_id)


async def list_sessions(
    *, user_id: str, q: str | None = None, limit: int = 50
) -> list[SessionRecord]:
    qs = SessionRecord.filter(user_id=user_id).order_by("-started_at").limit(limit)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(mood__icontains=q))
    return await qs


async def close_or_update_session(
    *, user_id: str, session_id: str, title: str | None, mood: str | None, close: bool = True
) -> SessionRecord | None:
    s = await get_session(user_id=user_id, session_id=session_id)
    if not s:
        return None
    if title is not None:
        s.title = title
    if mood is not None:
        s.mood = mood
    if close and not s.closed_at:
        s.closed_at = datetime.utcnow()
    await s.save()
    return s
