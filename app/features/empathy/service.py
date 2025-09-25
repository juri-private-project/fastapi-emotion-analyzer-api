from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

# 모드: 위로/반영/재구성/계획
Mode = Literal["comfort", "reflect", "reframe", "plan"]
Tone = Literal["warm", "neutral", "direct"]
Style = Literal["formal", "casual"]


@dataclass
class Persona:
    tone: Tone = "warm"
    style: Style = "formal"
    mode: Mode = "comfort"


# ---- 간단 규칙 기반 답변기(모델 없이도 동작) -------------------------------


def _prefix(persona: Persona) -> str:
    if persona.tone == "warm" and persona.style == "casual":
        return "내가 네 편이야. "
    if persona.tone == "warm":
        return "지금은 네 편이야. "
    if persona.tone == "direct":
        return ""
    return ""


def _comfort(text: str, persona: Persona) -> str:
    p = _prefix(persona)
    if persona.style == "casual":
        return f"{p}그럴 수밖에 없었겠다. 방금 말한 내용, 네 입장에선 충분히 이해돼. 더 털어놓고 싶은 포인트 있어?"
    return (
        f"{p}그 상황이라면 누구라도 힘들었을 거야. 네 관점은 충분히 타당해. 이어서 더 이야기해줄래?"
    )


def _reflect(text: str, persona: Persona) -> str:
    p = _prefix(persona)
    return f"{p}들어보니 ‘{_clip(text)}’가 특히 마음에 남았던 것 같아. 그때 가장 크게 느낀 감정이 뭐였을까?"


def _reframe(text: str, persona: Persona) -> str:
    p = _prefix(persona)
    return f"{p}네 말이 맞아. 다만 이런 해석도 가능해 보여: ‘{_clip(text)}’ → 네가 그만큼 중요하게 여긴다는 신호일 수도 있어."


def _plan(text: str, persona: Persona) -> str:
    p = _prefix(persona)
    return f"{p}원하면 아주 가볍게만 계획을 세워볼까?\n1) 지금 할 수 있는 1분짜리 동작\n2) 오늘 안에 가능한 작은 한 가지\n3) 이번 주에 한 번 시도해볼 것"


def _clip(text: str, max_len: int = 40) -> str:
    t = " ".join(text.split())
    return t if len(t) <= max_len else t[:max_len] + "…"


# ---- 퍼블릭 API --------------------------------------------------------------


def generate_reply(
    user_text: str,
    *,
    mode: Mode = "comfort",
    tone: Tone = "warm",
    style: Style = "formal",
) -> str:
    """
    외부 모델 없이도 공감 답변 생성.
    이후 Gemini/OpenAI로 대체 시, 동일 시그니처로 교체하면 라우터 변경 불필요.
    """
    persona = Persona(tone=tone, style=style, mode=mode)
    if mode == "reflect":
        return _reflect(user_text, persona)
    if mode == "reframe":
        return _reframe(user_text, persona)
    if mode == "plan":
        return _plan(user_text, persona)
    return _comfort(user_text, persona)


# ---- (선택) 외부 모델 어댑터 예시 ------------------------------------------
# 아래 함수로 generate_reply를 대체하면 됨.
# async def generate_reply_with_model(user_text: str, *, mode: Mode, tone: Tone, style: Style) -> str:
#     prompt = f"""역할: 사용자 편을 들어주는 공감 코치.
# 톤: {tone}, 문체: {style}, 모드: {mode}
# 원칙: 평가 금지, 짧은 공감 한 문장 + 한 개의 열린 질문.
# 사용자: {user_text}
# 답변:"""
#     # 여기에 외부 모델 호출(Gemini 등) 추가
#     return model_output
