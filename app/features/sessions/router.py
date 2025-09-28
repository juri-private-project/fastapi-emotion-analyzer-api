from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.core.auth import CurrentUser
from app.features.empathy.service import generate_reply
from app.features.messages.models import MessageRecord
from app.features.sessions.schemas import (
    ModeLiteral,
    SessionCreateIn,
    SessionOut,
    StyleLiteral,
    TalkIn,
    TalkOut,
    ToneLiteral,
)

from .models import ConversationSession

router = APIRouter(prefix="/sessions", tags=["sessions"])


def to_out(s: ConversationSession) -> SessionOut:
    return SessionOut(
        id=str(s.id),
        user_id=s.user_id,
        title=s.title,
        mood=s.mood,
        started_at=s.started_at,
        closed_at=s.closed_at,
    )


@router.post("", response_model=SessionOut)
async def create_session(user: CurrentUser, body: SessionCreateIn):
    s = await ConversationSession.create(user_id=str(user.id), title=body.title, mood=body.mood)
    return to_out(s)


@router.get("", response_model=list[SessionOut])
async def list_sessions(
    user: CurrentUser, q: str | None = Query(None), limit: int = Query(50, ge=1, le=1000)
):
    qs = ConversationSession.filter(user_id=str(user.id)).order_by("-started_at").limit(limit)
    if q:
        qs = qs.filter(title__icontains=q)  # 간단 검색
    rows = await qs
    return [to_out(r) for r in rows]


@router.post("/{session_id}/talk", response_model=TalkOut)
async def talk(
    session_id: str,
    user: CurrentUser,  # ✅ Depends() 기본값 금지
    body: TalkIn,  # ✅ Ellipsis(...) 제거
    mode: Annotated[ModeLiteral, Query()] = "comfort",  # ✅ 기본값은 '='로
    tone: Annotated[ToneLiteral, Query()] = "warm",  # ✅
    style: Annotated[StyleLiteral, Query()] = "casual",  # ✅
):
    s = await ConversationSession.get_or_none(id=session_id, user_id=str(user.id))
    if not s:
        raise HTTPException(status_code=404, detail="session_not_found")

    user_msg = await MessageRecord.create(
        session_id=session_id,
        user_id=str(user.id),
        role="user",
        content=body.text,
        meta={"mode": mode, "tone": tone, "style": style},
    )

    # ✅ 동기 함수 + 위치 인자, await 제거, 키워드(user_id/message) 제거
    reply_text = generate_reply(body.text, mode, tone, style)

    ai_msg = await MessageRecord.create(
        session_id=session_id,
        user_id=str(user.id),
        role="assistant",
        content=reply_text,
        meta={"mode": mode, "tone": tone, "style": style},
    )

    return TalkOut(
        user_message_id=str(user_msg.id),
        assistant_message_id=str(ai_msg.id),
        assistant_text=ai_msg.content,
    )
