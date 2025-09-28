# app/features/sessions/service.py
from __future__ import annotations

from app.features.empathy.service import generate_reply

from . import repository as repo
from .models import ConversationSession
from .schemas import (
    ModeLiteral,
    SessionCreateIn,
    SessionOut,
    StyleLiteral,
    TalkIn,
    TalkOut,
    ToneLiteral,
)


# ─────────────────────────────────────────────────────────────
# 변환 유틸: Model → Schema
# ─────────────────────────────────────────────────────────────
def _to_out(s: ConversationSession) -> SessionOut:
    return SessionOut(
        id=str(s.id),
        user_id=s.user_id,
        title=s.title,
        mood=s.mood,
        started_at=s.started_at,
        closed_at=s.closed_at,
    )


# ─────────────────────────────────────────────────────────────
# Service APIs (router에서 호출)
# ─────────────────────────────────────────────────────────────
async def create_session_for_user(*, user_id: str, body: SessionCreateIn) -> SessionOut:
    s = await repo.create_session(user_id=user_id, title=body.title, mood=body.mood)
    return _to_out(s)


async def list_sessions_for_user(
    *, user_id: str, q: str | None = None, limit: int = 50
) -> list[SessionOut]:
    rows = await repo.list_sessions_by_user(user_id=user_id, q=q, limit=limit)
    return [_to_out(r) for r in rows]


async def talk_in_session(
    *,
    user_id: str,
    session_id: str,
    body: TalkIn,
    mode: ModeLiteral,
    tone: ToneLiteral,
    style: StyleLiteral,
) -> TalkOut:
    """
    1) 세션 소유권/존재 확인
    2) 사용자 메시지 저장
    3) 공감 응답 생성(generate_reply: 동기 함수)
    4) AI 메시지 저장
    5) TalkOut 반환
    """
    s = await repo.get_session_for_user(user_id=user_id, session_id=session_id)
    if not s:
        # 라우터에서 404로 매핑할 수 있게 예외 대신 None을 반환하려면 계약 변경 필요
        # 여기서는 명확히 에러를 올림.
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="세션을 찾을 수 없습니다.")

    user_msg = await repo.create_user_message(
        session_id=session_id,
        user_id=user_id,
        content=body.text,
        mode=mode,
        tone=tone,
        style=style,
    )

    reply_text = generate_reply(body.text, mode, tone, style)

    ai_msg = await repo.create_ai_message(
        session_id=session_id,
        user_id=user_id,
        content=reply_text,
        mode=mode,
        tone=tone,
        style=style,
    )

    return TalkOut(
        user_message_id=str(user_msg.id),
        assistant_message_id=str(ai_msg.id),
        assistant_text=ai_msg.content,
    )
