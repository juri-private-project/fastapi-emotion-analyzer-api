from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.auth import CurrentUser
from app.features.messages.models import MessageRecord

from .schemas import MessageOut
from .service import list_messages_for_session

router = APIRouter(prefix="/messages", tags=["messages"])


def to_out(m: MessageRecord) -> MessageOut:
    """Tortoise 모델 → Pydantic 스키마 변환"""
    return MessageOut(
        id=str(m.id),
        session_id=str(m.session_id),
        user_id=str(m.user_id),
        role=str(m.role),
        content=m.content,
        meta=m.meta or {},
        created_at=m.created_at,
    )


@router.get("/session/{session_id}", response_model=list[MessageOut])
async def list_session_messages(
    user: CurrentUser,
    session_id: str,
    limit: int = Query(200, ge=1, le=1000),
    before_message_id: str | None = Query(None, alias="before"),
):
    rows = await list_messages_for_session(
        session_id=session_id,
        user_id=str(user.id),
        limit=limit,
        before_message_id=before_message_id,
    )
    return [to_out(m) for m in rows]
