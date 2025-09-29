from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Iterable
import logging
from typing import cast

import google.generativeai as genai

from app.core.config import settings
from app.features.sessions.schemas import ModeLiteral, StyleLiteral, ToneLiteral

logger = logging.getLogger(__name__)

# ----------------------------
# 프롬프트 가이드
# ----------------------------
MODE_GUIDE = {
    "comfort": "핵심: 공감과 안정감. 판단·충고 최소화. 사용자의 감정을 먼저 요약하고 수용해줘. 대신 과한 공감 금지",
    "reflect": "핵심: 거울처럼 비춰주기. 감정·욕구·사실을 나눠 정리하고 질문 1개로 마무리.",
    "reframe": "핵심: 관점 전환. 다른 가능성 1~2개 제안. 과한 낙관 금지.",
    "plan": "핵심: 실행 한 걸음. 5분 이내 가능한 구체 행동 1~2개 제안.",
}
TONE_GUIDE = {
    "warm": "말투: 따뜻하고 다정. 위로의 말 한 문장 포함.",
    "neutral": "말투: 담백하고 균형. 과장 금지.",
    "direct": "말투: 명료하고 단정. 공손함 유지.",
}
STYLE_GUIDE = {
    "casual": "문체: 이모지 남용 금지, 반말와 구어체로 털털한 친구 같은 느낌, 짧은 문장. .",
    "formal": "문체: 정중한 문장. 불필요한 수식 줄이기.",
}


def build_system_prompt(mode: ModeLiteral, tone: ToneLiteral, style: StyleLiteral) -> str:
    return (
        "역할: 감정 상담 파트너.\n"
        f"{MODE_GUIDE[mode]}\n"
        f"{TONE_GUIDE[tone]}\n"
        f"{STYLE_GUIDE[style]}\n\n"
        "규칙:\n"
        "- 비난/진단/의료 조언 금지\n"
        "- 한 번에 4~6문장 이내\n"
        "- 목록은 1~3개만\n"
        "- 한국어로 답변"
    )


genai.configure(
    api_key=settings.GEMINI_API_KEY,
    transport="rest",
    client_options={"api_endpoint": "generativelanguage.googleapis.com"},
)

MODEL_NAME = getattr(settings, "AI_MODEL_NAME", "gemini-2.5-flash")
MAX_TOKENS = min(getattr(settings, "AI_MAX_TOKENS", 512), 1024)
TEMPERATURE = getattr(settings, "AI_TEMPERATURE", 0.7)


def build_model(system: str) -> genai.GenerativeModel:
    return genai.GenerativeModel(
        model_name=MODEL_NAME,
        system_instruction=system,
    )


def _extract_text(ev: object) -> Iterable[str]:
    # 1) ev.text
    txt = getattr(ev, "text", None)
    if isinstance(txt, str) and txt.strip():
        yield txt
    # 2) candidates[0].content.parts[*].text
    candidates = getattr(ev, "candidates", None) or []
    if not candidates:
        return
    content = getattr(candidates[0], "content", None)
    parts = getattr(content, "parts", None) or []
    for p in parts:
        ptxt = getattr(p, "text", None)
        if isinstance(ptxt, str) and ptxt.strip():
            yield ptxt


async def stream_llm(
    system: str, user: str, idle_timeout: float = 15.0
) -> AsyncGenerator[str, None]:
    """
    동기 스트리밍을 워커 스레드에서 돌리고,
    메인 이벤트 루프의 asyncio.Queue로 안전하게 브리지한다.
    """
    model = build_model(system)

    # ✅ 고유 센티넬 객체 사용 (None 대신)
    SENTINEL: object = object()

    # 큐 타입: str | object (센티넬)
    q: asyncio.Queue[str | object] = asyncio.Queue()

    loop = asyncio.get_running_loop()

    def _producer() -> None:
        try:
            it = model.generate_content(
                user,
                stream=True,
                generation_config=genai.types.GenerationConfig(
                    temperature=TEMPERATURE,
                    max_output_tokens=MAX_TOKENS,
                ),
            )
            for ev in it:
                for piece in _extract_text(ev):
                    if piece and piece.strip():
                        asyncio.run_coroutine_threadsafe(q.put(piece), loop)
        finally:
            # 종료 신호
            asyncio.run_coroutine_threadsafe(q.put(SENTINEL), loop)

    loop.run_in_executor(None, _producer)

    while True:
        try:
            item = await asyncio.wait_for(q.get(), timeout=idle_timeout)
        except TimeoutError:
            break

        if item is SENTINEL:
            break

        # 여기서 item은 str로 안전
        yield cast(str, item)
