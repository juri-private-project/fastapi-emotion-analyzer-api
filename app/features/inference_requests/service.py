from __future__ import annotations

import time
from typing import Any

from .models import RequestStatus
from .providers.gemini import GeminiProvider
from .repository import complete_request_err, complete_request_ok, create_feedback, create_request


def _select_provider(model_name: str, model_version: str) -> GeminiProvider | None:
    """
    간단 라우팅:
      - 이름에 'gemini' 포함 → GeminiProvider
      - 그 외 → 로컬 에코
    """
    if "gemini" in model_name.lower():
        return GeminiProvider(model_name=f"{model_name}:{model_version}")
    return None  # fallback to echo


async def run_inference(
    *, user_id: str, model_name: str, model_version: str, input_meta: dict[str, Any]
) -> tuple[str, str, dict[str, Any], int | None, str | None]:
    req = await create_request(
        user_id=user_id, model_name=model_name, model_version=model_version, input_meta=input_meta
    )
    t0 = time.perf_counter()
    try:
        provider = _select_provider(model_name, model_version)
        if provider:
            out = await provider.run(input_meta=input_meta)
        else:
            out = {"reply": {"echo": input_meta}, "provider": "echo"}

        latency_ms = int((time.perf_counter() - t0) * 1000)
        await complete_request_ok(
            request_id=str(req.id), latency_ms=latency_ms, output=out, score={}
        )
        return str(req.id), RequestStatus.OK.value, out, latency_ms, None
    except Exception:  # noqa: BLE001
        await complete_request_err(request_id=str(req.id), error_code="MODEL_ERR")
        return str(req.id), RequestStatus.ERR.value, {}, None, "MODEL_ERR"


async def submit_feedback(
    *,
    request_id: str | None,
    prediction_id: str | None,
    user_id: str,
    rating: int | None,
    label: str | None,
    comment: str | None,
) -> str:
    fb = await create_feedback(
        request_id=request_id,
        prediction_id=prediction_id,
        user_id=user_id,
        rating=rating,
        label=label,
        comment=comment,
    )
    return str(fb.id)
