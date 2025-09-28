from __future__ import annotations

from typing import Any

from tortoise.queryset import QuerySet

from .models import MessageRecord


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
    limit: int = 100,
    before_message_id: str | None = None,
) -> list[MessageRecord]:
    """
    특정 사용자의 특정 세션 메시지들을 최신순으로 조회.
    - before_message_id 가 있으면 해당 메시지 '이전'만 가져오는 페이지네이션 지원.
    """
    qs: QuerySet[MessageRecord] = MessageRecord.filter(
        session_id=session_id,
        user_id=user_id,  # 소유권 보호
    ).order_by("-created_at")

    if before_message_id:
        anchor = await MessageRecord.get_or_none(
            id=before_message_id, session_id=session_id, user_id=user_id
        )
        if anchor:
            qs = qs.filter(created_at__lt=anchor.created_at)

    rows = await qs.limit(limit)
    return list(rows)
