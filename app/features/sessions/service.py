# app/features/sessions/service.py
from __future__ import annotations

from collections.abc import AsyncGenerator
import logging

from fastapi import HTTPException

from app.features.empathy.prompt import build_system_prompt, stream_llm
from app.features.messages import repository as msg_repo
from app.features.sessions import repository as session_repo

from .models import ConversationSession
from .schemas import (
    ModeLiteral,
    SessionCreateIn,
    SessionOut,
    StyleLiteral,
    TalkIn,
    ToneLiteral,
)

log = logging.getLogger("perf")


# ─────────────────────────────────────────────────────────────
# 변환 유틸: Model → Schema
# ─────────────────────────────────────────────────────────────
def _to_out(s: ConversationSession) -> SessionOut:
    return SessionOut(
        id=str(s.id),
        user_id=s.user_id,
        title=s.title,
        started_at=s.started_at,
        closed_at=s.closed_at,
    )


# ─────────────────────────────────────────────────────────────
# Service APIs (router에서 호출)
# ─────────────────────────────────────────────────────────────
async def create_session_for_user(*, user_id: str, body: SessionCreateIn) -> SessionOut:
    s = await session_repo.create_session(user_id=user_id, title=body.title)
    return _to_out(s)


async def list_sessions_for_user(
    *, user_id: str, q: str | None = None, limit: int = 50
) -> list[SessionOut]:
    rows = await session_repo.list_user_sessions(user_id=user_id, q=q, limit=limit)
    return [_to_out(r) for r in rows]


async def talk_in_session_stream(
    *,
    user_id: str,
    session_id: str,
    body: TalkIn,
    mode: ModeLiteral,
    tone: ToneLiteral,
    style: StyleLiteral,
) -> AsyncGenerator[str, None]:
    if not await session_repo.get_user_session(user_id=user_id, session_id=session_id):
        raise HTTPException(status_code=404, detail="세션을 찾을 수 없습니다.")

    await msg_repo.create_user_message(
        session_id=session_id, user_id=user_id, content=body.text, mode=mode, tone=tone, style=style
    )
    ai_msg = await msg_repo.create_ai_message(
        session_id=session_id, user_id=user_id, content="", mode=mode, tone=tone, style=style
    )

    system = build_system_prompt(mode, tone, style)
    chunks: list[str] = []
    try:
        async for delta in stream_llm(system, body.text, idle_timeout=15.0):
            chunks.append(delta)
            yield delta
    finally:
        await msg_repo.update_ai_message_content(
            message_id=str(ai_msg.id),
            content="".join(chunks).strip(),
        )
