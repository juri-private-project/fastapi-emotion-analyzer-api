# app/features/sessions/repository.py
from __future__ import annotations

from tortoise.expressions import Q

from .models import ConversationSession


# ─────────────────────────────────────────────────────────────
# Session CRUD
# ─────────────────────────────────────────────────────────────
async def create_session(*, user_id: str, title: str | None) -> ConversationSession:
    """세션 생성"""
    return await ConversationSession.create(user_id=user_id, title=title)


async def get_user_session(*, user_id: str, session_id: str) -> ConversationSession | None:
    """
    유저 소유의 특정 세션 단건 조회.
    소유권 검증 포함. 없으면 None.
    """
    return await ConversationSession.get_or_none(id=session_id, user_id=user_id)


async def list_user_sessions(
    *, user_id: str, q: str | None = None, limit: int = 50
) -> list[ConversationSession]:
    """
    유저 소유 세션 목록(최신순).
    q가 있으면 제목에 부분검색.
    """
    qs = ConversationSession.filter(user_id=user_id).order_by("-started_at").limit(limit)
    if q:
        qs = qs.filter(Q(title__icontains=q))
    return await qs
