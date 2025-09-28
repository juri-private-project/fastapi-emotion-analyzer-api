# app/features/inference_requests/repository.py
from __future__ import annotations

from datetime import datetime
from typing import Any

from .models import PredictionRecord, RequestRecord


async def list_by_user(*, user_id: str, limit: int = 100) -> list[RequestRecord]:
    """
    특정 유저의 최근 요청 N건을 최신순으로 반환.
    """
    rows = await RequestRecord.filter(user_id=user_id).order_by("-created_at").limit(limit)
    return list(rows)


async def save_request_and_prediction(
    *,
    user_id: str,
    model_name: str,
    model_version: str,
    output: dict[str, Any],
    score: dict[str, Any],
    meta: dict[str, Any],
    latency_ms: int | None,
) -> tuple[str, datetime]:
    """
    요청 레코드와 예측 레코드를 함께 저장하고
    (request_id, created_at)을 반환.
    """
    req = await RequestRecord.create(
        user_id=user_id,
        model_name=model_name,
        model_version=model_version,
        status="OK",  # Enum 대신 리터럴로 지정하면 mypy 안정적
        latency_ms=latency_ms,
        input_meta={"prompt_len": len(meta.get("prompt", ""))} if "prompt" in meta else {},
    )
    await PredictionRecord.create(
        request_id=req.id,
        output=output,
        score=score,
        meta=meta,
    )
    return str(req.id), req.created_at


__all__ = ["list_by_user", "save_request_and_prediction"]
