from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from app.core.auth import CurrentUser
from app.features.sessions.schemas import (
    ModeLiteral,
    SessionCreateIn,
    SessionOut,
    StyleLiteral,
    TalkIn,
    ToneLiteral,
)
from app.features.sessions.service import (
    create_session_for_user,
    list_sessions_for_user,
    talk_in_session_stream,
)

from .models import ConversationSession

router = APIRouter(prefix="/sessions", tags=["sessions"])


# ─────────────────────────────────────────────────────────────
# 유틸: 모델 → 응답 스키마 변환
# ─────────────────────────────────────────────────────────────
def to_out(s: ConversationSession) -> SessionOut:
    return SessionOut(
        id=str(s.id),
        user_id=s.user_id,
        title=s.title,
        started_at=s.started_at,
        closed_at=s.closed_at,
    )


# ─────────────────────────────────────────────────────────────
# POST /sessions
# - 새 감정 대화 세션 생성(제목/기분 옵션)
# - 현재 사용자 소유로 세션 레코드를 만든다
# ─────────────────────────────────────────────────────────────
@router.post("", response_model=SessionOut)
async def create_session(user: CurrentUser, body: SessionCreateIn):
    return await create_session_for_user(user_id=str(user.id), body=body)


# ─────────────────────────────────────────────────────────────
# GET /sessions
# - 내 세션 목록 조회(최신 순)
# - q 파라미터로 제목 부분 검색, limit로 최대 N개 제한
# ─────────────────────────────────────────────────────────────
@router.get("", response_model=list[SessionOut])
async def list_sessions(
    user: CurrentUser,
    q: str | None = Query(None, description="제목 검색어"),
    limit: int = Query(50, ge=1, le=1000, description="가져올 최대 개수"),
):
    return await list_sessions_for_user(user_id=str(user.id), q=q, limit=limit)


# ─────────────────────────────────────────────────────────────
# POST /api/sessions/{session_id}/talk
# - 텍스트 고민 전송 → AI 응답 반환(완료 후 한번에)
# - 비동기 LLM 호출 (이벤트루프 블록 방지)
# ─────────────────────────────────────────────────────────────
@router.post("/{session_id}/talk/stream")
async def post_talk_stream(
    session_id: str,
    user: CurrentUser,
    body: TalkIn,
    mode: Annotated[ModeLiteral, Query(description="대화 모드")] = "comfort",
    tone: Annotated[ToneLiteral, Query(description="말투")] = "warm",
    style: Annotated[StyleLiteral, Query(description="문체")] = "casual",
):
    async def iterator() -> AsyncGenerator[str, None]:
        async for chunk in talk_in_session_stream(
            user_id=str(user.id),
            session_id=session_id,
            body=body,
            mode=mode,
            tone=tone,
            style=style,
        ):
            yield f"data: {chunk}\n\n"
        yield "event: done\ndata: [DONE]\n\n"

    return StreamingResponse(iterator(), media_type="text/event-stream")
