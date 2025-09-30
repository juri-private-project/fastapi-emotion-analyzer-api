from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.auth import CurrentUser

from .schemas import MessageOut
from .service import list_messages_for_session

router = APIRouter(prefix="/messages", tags=["messages"])

# ─────────────────────────────────────────────────────────────
# GET /sessions/{session_id}
# - 내 소유의 특정 세션 ID로 조회(최신순 정렬, 보통 0~1건)
# - limit로 최대 N개 제한 (호환용; 보통 1이면 충분)
# ─────────────────────────────────────────────────────────────


@router.get("/{session_id}", response_model=list[MessageOut])
async def list_session_messages(
    user: CurrentUser,
    session_id: str,
    limit: int = Query(50, ge=1, le=1000, description="가져올 최대 개수"),
    before_message_id: str | None = Query(None, alias="before"),
):
    return await list_messages_for_session(
        session_id=session_id,
        user_id=str(user.id),
        limit=limit,
        before_message_id=before_message_id,
    )
