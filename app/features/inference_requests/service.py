from __future__ import annotations

from datetime import datetime
from typing import Any

from .models import RequestRecord
from .providers.gemini import GeminiProvider

# ✅ 레포 함수들을 명시적으로 임포트
from .repository import (
    list_by_user as repo_list_by_user,
)
from .repository import (
    save_request_and_prediction as repo_save_request_and_prediction,
)


async def list_requests_for_user(*, user_id: str, limit: int = 100) -> list[RequestRecord]:
    rows = await repo_list_by_user(user_id=user_id, limit=limit)
    return rows


async def run_inference(
    *,
    user_id: str,
    model_name: str,
    model_version: str,
    prompt: str,
    options: dict[str, Any] | None,
) -> dict[str, Any]:
    provider = GeminiProvider(model_name=model_name)
    output, score, meta, latency_ms = await provider.generate(
        prompt=prompt,
        options=options or {},
    )

    request_id, created_at = await repo_save_request_and_prediction(
        user_id=user_id,
        model_name=model_name,
        model_version=model_version,
        output=output,
        score=score,
        meta=meta,
        latency_ms=latency_ms,
    )

    return {
        "request_id": request_id,
        "output": output,
        "score": score,
        "meta": meta,
        "latency_ms": latency_ms,
        "created_at": created_at if isinstance(created_at, datetime) else datetime.utcnow(),
    }
