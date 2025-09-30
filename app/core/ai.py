from __future__ import annotations

import os
from typing import Any

# 환경변수
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")  # 필수
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")


class AIProviderError(Exception):
    pass


async def call_gemini_chat(
    *, system_prompt: str, user_content: dict[str, Any] | str, model: str | None = None
) -> dict[str, Any]:
    """
    간단 텍스트 채팅 호출 어댑터.
    실제 라이브러리 의존을 피하기 위해, 여기서는 '형식'만 잡는다.
    - 추후 google-generativeai SDK 또는 Vertex AI로 교체.
    """
    if not GEMINI_API_KEY:
        raise AIProviderError("GEMINI_API_KEY missing")

    # --- 여기에 실제 호출 로직 연결 ---
    # 예시 (SDK 사용 시):
    # import google.generativeai as genai
    # genai.configure(api_key=GEMINI_API_KEY)
    # mdl = genai.GenerativeModel(model or GEMINI_MODEL, system_instruction=system_prompt)
    # resp = await mdl.generate_content_async(user_content if isinstance(user_content, str) else user_content["text"])
    # txt = resp.text

    # 데모: 바로 에코 + 역할 반영
    txt = f"(gemini mock) {str(user_content)[:200]}"

    return {"text": txt, "model": model or GEMINI_MODEL}
