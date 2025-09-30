# app/features/empathy/prompt.py
from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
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
    "casual": "문체: 이모지 남용 금지, 반말과 구어체로 친한 친구같은 편안한 톤, 짧은 문장.",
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


# Gemini 클라이언트 설정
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


def _extract_full_text(ev: object) -> str | None:
    """
    이벤트 한 건에서 '현재까지의 전체 텍스트'를 최대한 안정적으로 추출.
    - 우선순위 1: ev.text (대부분 누적본으로 들어옴)
    - 우선순위 2: candidates[0].content.parts[*].text 이어붙인 값
    """
    txt = getattr(ev, "text", None)
    if isinstance(txt, str) and txt:
        return txt

    candidates = getattr(ev, "candidates", None)
    if isinstance(candidates, list) and candidates:
        content = getattr(candidates[0], "content", None)
        parts = getattr(content, "parts", None)
        if isinstance(parts, list):
            joined = "".join((getattr(p, "text", "") or "") for p in parts)
            if joined:
                return joined

    return None


async def stream_llm(
    system: str,
    user: str,
    idle_timeout: float = 15.0,
) -> AsyncGenerator[str, None]:
    """
    Gemini의 스트리밍 결과를 받아 '증분(delta)만' 비동기로 내보낸다.
    - 동기 스트림을 워커 스레드에서 돌리고 asyncio.Queue로 브리지
    - 같은 내용이 다른 필드로 중복 도착해도 누적(accum) 기준으로 한 번만 방출
    """
    model = build_model(system)

    # 누적 텍스트(지금까지 클라로 보낸 전체)
    accum = ""

    # 종료 신호 전파용 센티넬
    SENTINEL: object = object()

    # 워커 → 이벤트루프 전달 큐
    q: asyncio.Queue[str | object] = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def _producer() -> None:
        nonlocal accum
        try:
            iterator = model.generate_content(
                user,
                stream=True,
                generation_config=genai.types.GenerationConfig(
                    temperature=TEMPERATURE,
                    max_output_tokens=MAX_TOKENS,
                ),
            )
            for ev in iterator:
                full = _extract_full_text(ev)
                if not full:
                    continue

                # 증분 계산
                if full.startswith(accum):
                    delta = full[len(accum) :]
                else:
                    # 누적 규칙이 꼬였을 때 방어적으로 전체를 델타로 취급
                    delta = full

                if delta and delta.strip():
                    accum = full
                    # 워커 스레드 → 메인 루프 안전 전달
                    asyncio.run_coroutine_threadsafe(q.put(delta), loop)
        finally:
            asyncio.run_coroutine_threadsafe(q.put(SENTINEL), loop)

    # 프로듀서를 워커 스레드로 실행
    loop.run_in_executor(None, _producer)

    # 컨슈머: idle_timeout 동안 이벤트 없으면 종료
    while True:
        try:
            item = await asyncio.wait_for(q.get(), timeout=idle_timeout)
        except TimeoutError:
            # 일정 시간 무응답이면 스트림 종료
            break

        if item is SENTINEL:
            break

        yield cast(str, item)
