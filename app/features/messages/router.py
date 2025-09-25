from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query

from app.features.messages.schemas import MessageCreateIn, MessageOut

from .models import MessageRecord

router = APIRouter(prefix="/messages", tags=["messages"])


def require_user_id(x_user_id: Annotated[str | None, Header(None)]) -> str:
    if not x_user_id:
        raise HTTPException(401, "X-User-Id header required")
    return x_user_id


def to_out(m: MessageRecord) -> MessageOut:
    return MessageOut(
        id=str(m.id),
        session_id=m.session_id,
        user_id=m.user_id,
        role=m.role,
        content=m.content,
        meta=m.meta,
        created_at=m.created_at,
    )


@router.post("", response_model=MessageOut)
async def create_message(
    body: MessageCreateIn,
    user_id: Annotated[str, Depends(require_user_id)],
):
    m = await MessageRecord.create(
        session_id=body.session_id,
        user_id=user_id,
        role=body.role,
        content=body.content,
        meta=body.meta or {},
    )
    return to_out(m)


@router.get("/by-session/{session_id}", response_model=list[MessageOut])
async def list_by_session(
    session_id: str,
    user_id: Annotated[str, Depends(require_user_id)],
    after: Annotated[datetime | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=2000)] = 200,
):
    qs = MessageRecord.filter(session_id=session_id, user_id=user_id)
    if after:
        qs = qs.filter(created_at__gt=after)
    rows = await qs.order_by("created_at").limit(limit)
    return [to_out(r) for r in rows]
