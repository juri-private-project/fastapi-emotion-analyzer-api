# app/features/sessions/repository.py
from __future__ import annotations

from tortoise.expressions import Q

from app.features.messages.models import MessageRecord

from .models import ConversationSession


# ─────────────────────────────────────────────────────────────
# Session CRUD
# ─────────────────────────────────────────────────────────────
async def create_session(
    *, user_id: str, title: str | None, mood: str | None
) -> ConversationSession:
    """세션 생성"""
    return await ConversationSession.create(user_id=user_id, title=title, mood=mood)


async def get_session_for_user(*, user_id: str, session_id: str) -> ConversationSession | None:
    """사용자의 세션 단건 조회(소유권 검증 포함)"""
    return await ConversationSession.get_or_none(id=session_id, user_id=user_id)


async def list_sessions_by_user(
    *, user_id: str, q: str | None = None, limit: int = 50
) -> list[ConversationSession]:
    """
    사용자 세션 목록(최신순). q가 있으면 제목/무드에 부분검색.
    """
    qs = ConversationSession.filter(user_id=user_id).order_by("-started_at").limit(limit)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(mood__icontains=q))
    return await qs


# ─────────────────────────────────────────────────────────────
# Message I/O (세션 내 대화 저장)
# ─────────────────────────────────────────────────────────────
async def create_user_message(
    *, session_id: str, user_id: str, content: str, mode: str, tone: str, style: str
) -> MessageRecord:
    """사용자 메시지 생성"""
    return await MessageRecord.create(
        session_id=session_id,
        user_id=user_id,
        role="user",
        content=content,
        meta={"mode": mode, "tone": tone, "style": style},
    )


async def create_ai_message(
    *, session_id: str, user_id: str, content: str, mode: str, tone: str, style: str
) -> MessageRecord:
    """AI 응답 메시지 생성"""
    return await MessageRecord.create(
        session_id=session_id,
        user_id=user_id,
        role="assistant",
        content=content,
        meta={"mode": mode, "tone": tone, "style": style},
    )
