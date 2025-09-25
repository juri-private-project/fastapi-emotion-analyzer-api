from __future__ import annotations

from datetime import datetime
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel
from tortoise.expressions import Q

from app.features.empathy.service import (
    Mode,
    Style,
    Tone,
    generate_reply,
)  # ✅ Literal 타입 가져오기
from app.features.messages.models import MessageRecord
from app.features.sessions.schemas import SessionCreateIn, SessionOut, TalkIn, TalkOut

from .models import SessionRecord

router = APIRouter(prefix="/sessions", tags=["sessions"])


def require_user_id(x_user_id: Annotated[str | None, Header(None)]) -> str:
    if not x_user_id:
        raise HTTPException(401, "X-User-Id header required")
    return x_user_id


def to_out(s: SessionRecord) -> SessionOut:
    return SessionOut(
        id=str(s.id),
        user_id=s.user_id,
        title=s.title,
        mood=s.mood,
        started_at=s.started_at,
        closed_at=s.closed_at,
    )


@router.post("", response_model=SessionOut)
async def create_session(
    body: SessionCreateIn,
    user_id: Annotated[str, Depends(require_user_id)],
):
    s = await SessionRecord.create(user_id=user_id, title=body.title, mood=body.mood)
    return to_out(s)


@router.get("", response_model=list[SessionOut])
async def list_sessions(
    user_id: Annotated[str, Depends(require_user_id)],
    q: Annotated[str | None, Query(description="제목/무드 검색")] = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 50,
):
    qs = SessionRecord.filter(user_id=user_id).order_by("-started_at").limit(limit)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(mood__icontains=q))
    rows = await qs
    return [to_out(r) for r in rows]


@router.get("/{session_id}", response_model=SessionOut)
async def get_session(
    session_id: str,
    user_id: Annotated[str, Depends(require_user_id)],
):
    s = await SessionRecord.get_or_none(id=session_id, user_id=user_id)
    if not s:
        raise HTTPException(404, "not_found")
    return to_out(s)


class SessionCloseIn(BaseModel):
    title: str | None = None
    mood: str | None = None
    close: bool = True


@router.patch("/{session_id}", response_model=SessionOut)
async def close_or_update_session(
    session_id: str,
    body: SessionCloseIn,
    user_id: Annotated[str, Depends(require_user_id)],
):
    s = await SessionRecord.get_or_none(id=session_id, user_id=user_id)
    if not s:
        raise HTTPException(404, "not_found")
    if body.title is not None:
        s.title = body.title
    if body.mood is not None:
        s.mood = body.mood
    if body.close and not s.closed_at:
        s.closed_at = datetime.utcnow()
    await s.save()
    return to_out(s)


# ── talk API ──────────────────────────────────────────────────────────────────
@router.post("/{session_id}/talk", response_model=TalkOut)
async def talk(
    session_id: str,
    body: TalkIn,
    user_id: Annotated[str, Depends(require_user_id)],
):
    s = await SessionRecord.get_or_none(id=session_id, user_id=user_id)
    if not s:
        raise HTTPException(404, "session_not_found")

    user_msg = await MessageRecord.create(
        session_id=session_id,
        user_id=user_id,
        role="user",
        content=body.text,
        meta={"mode": body.mode, "tone": body.tone, "style": body.style},
    )

    # ✅ mypy가 body.mode/tone/style을 str로 추론하므로 Literal로 캐스팅
    reply = generate_reply(
        body.text,
        mode=cast(Mode, body.mode),
        tone=cast(Tone, body.tone),
        style=cast(Style, body.style),
    )

    ai_msg = await MessageRecord.create(
        session_id=session_id,
        user_id=user_id,
        role="assistant",
        content=reply,
        meta={"mode": body.mode, "tone": body.tone, "style": body.style},
    )

    return TalkOut(
        user_message_id=str(user_msg.id),
        assistant_message_id=str(ai_msg.id),
        assistant_text=ai_msg.content,
    )
