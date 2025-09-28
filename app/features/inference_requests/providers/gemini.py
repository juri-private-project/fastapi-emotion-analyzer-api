from __future__ import annotations

import time
from typing import Any


class GeminiProvider:
    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or "gemini-1.5-pro"

    async def generate(
        self,
        *,
        prompt: str,
        options: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], int | None]:
        """
        실제 연동 전까지는 더미 구현으로 타입/흐름 보장.
        (실서비스에서는 Google Gemini SDK 호출로 교체)
        """
        t0 = time.perf_counter()
        # --- 여기에 실제 모델 호출 로직을 붙이면 됨 ---
        text = f"[gemini/{self.model_name}] {prompt[:200]}"
        # ------------------------------------------------
        latency_ms = int((time.perf_counter() - t0) * 1000)

        output = {"text": text}
        score: dict[str, Any] = {}
        meta: dict[str, Any] = {
            "provider": "gemini",
            "model": self.model_name,
            "options": options,
            "prompt": prompt,
        }
        return output, score, meta, latency_ms
