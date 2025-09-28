from __future__ import annotations

from app.features.empathy.service import Mode, Style, Tone, generate_reply
from app.features.messages.service import create_message
from app.features.sessions.service import get_session
from app.features.users.models import UserRole


async def process_talk(
    *,
    user_id: str,
    session_id: str,
    text: str,
    mode: Mode = "comfort",
    tone: Tone = "warm",
    style: Style = "formal",
) -> tuple[str, str, str]:
    """
    1) 사용자 메시지 저장
    2) 공감 엔진 호출
    3) AI 메시지 저장
    반환: (user_message_id, assistant_message_id, assistant_text)
    """
    s = await get_session(user_id=user_id, session_id=session_id)
    if not s:
        raise ValueError("session_not_found")

    user_msg = await create_message(
        user_id=user_id,
        session_id=session_id,
        role=UserRole.user,
        content=text,
        meta={"mode": mode, "tone": tone, "style": style},
    )

    reply = generate_reply(text, mode=mode, tone=tone, style=style)

    ai_msg = await create_message(
        user_id=user_id,
        session_id=session_id,
        role="assistant",
        content=reply,
        meta={"mode": mode, "tone": tone, "style": style},
    )

    return (str(user_msg.id), str(ai_msg.id), ai_msg.content)
