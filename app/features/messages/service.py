from __future__ import annotations

from typing import Any

from app.features.messages.schemas import MessageOut

from . import repository as repo
from .models import MessageRecord


# ─────────────────────────────────────────────────────────────
# 변환 유틸: Model → Schema
# ─────────────────────────────────────────────────────────────
def _to_out(s: MessageRecord) -> MessageOut:
    return MessageOut(
        id=str(s.id),
        session_id=s.session_id,
        user_id=s.user_id,
        role=s.role,
        content=s.content,
        meta=s.meta or {},
        created_at=s.created_at,
    )


async def create_message(
    *, user_id: str, session_id: str, role: str, content: str, meta: dict[str, Any] | None
) -> MessageRecord:
    return await MessageRecord.create(
        session_id=session_id, user_id=user_id, role=role, content=content, meta=meta or {}
    )


async def list_messages_for_session(
    *,
    session_id: str,
    user_id: str,
    limit: int = 50,
    before_message_id: str | None = None,
) -> list[MessageOut]:
    """
    특정 사용자의 특정 세션 메시지들을 최신순으로 조회.
    - before_message_id 가 있으면 해당 메시지 '이전'만 가져오는 페이지네이션 지원.
    """
    rows = await repo.list_user_messages_by_session_id(
        session_id=session_id,
        user_id=user_id,
        limit=limit,
        before_message_id=before_message_id,
    )
    return [_to_out(r) for r in rows]
