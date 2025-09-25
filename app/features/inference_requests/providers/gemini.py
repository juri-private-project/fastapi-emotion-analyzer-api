from __future__ import annotations

from typing import Any

from app.core.ai import call_gemini_chat

SYSTEM_PROMPT = (
    "역할: 사용자 편을 들어주는 공감 코치. 평가 금지, 먼저 공감 한 문장, 짧은 열린 질문 한 개."
)


class GeminiProvider:
    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name

    async def run(self, *, input_meta: dict[str, Any]) -> dict[str, Any]:
        # 기대 input_meta: {"text": "...", "tone": "...", "style": "..."}
        text = input_meta.get("text") or str(input_meta)
        resp = await call_gemini_chat(
            system_prompt=SYSTEM_PROMPT, user_content=text, model=self.model_name
        )
        return {"reply": resp.get("text", ""), "provider": "gemini", "model": resp.get("model")}
