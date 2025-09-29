from tortoise.queryset import QuerySet

from app.features.messages.models import MessageRecord


async def list_user_messages_by_session_id(
    *,
    session_id: str,
    user_id: str,
    limit: int = 50,
    before_message_id: str | None = None,
) -> list[MessageRecord]:
    """
    유저 소유의 특정 session_id만 목록 형태로 반환(오래된순).
    실질적으로 0~1건 반환. (호환성 유지용)
    """
    qs: QuerySet[MessageRecord] = MessageRecord.filter(
        session_id=session_id,
        user_id=user_id,
    ).order_by("created_at")

    if before_message_id:
        anchor = await MessageRecord.get_or_none(
            id=before_message_id, session_id=session_id, user_id=user_id
        )
        if anchor:
            qs = qs.filter(created_at__lt=anchor.created_at)

    return await qs.limit(limit)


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


async def update_ai_message_content(*, message_id: str, content: str) -> None:
    await MessageRecord.filter(id=message_id).update(content=content)
