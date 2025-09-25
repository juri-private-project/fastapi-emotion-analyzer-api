from __future__ import annotations

from typing import Any

from .models import FeedbackRecord, PredictionRecord, RequestRecord, RequestStatus


async def get_feedback_by_id(feedback_id: str) -> FeedbackRecord | None:
    return await FeedbackRecord.get_or_none(id=feedback_id)


async def create_request(
    *, user_id: str, model_name: str, model_version: str, input_meta: dict[str, Any]
) -> RequestRecord:
    return await RequestRecord.create(
        user_id=user_id, model_name=model_name, model_version=model_version, input_meta=input_meta
    )


async def complete_request_ok(
    *,
    request_id: str,
    latency_ms: int | None,
    output: dict[str, Any],
    score: dict[str, Any] | None = None,
) -> tuple[RequestRecord, PredictionRecord]:
    req: RequestRecord = await RequestRecord.get(id=request_id)
    req.status = RequestStatus.OK
    if latency_ms is not None:  # ✅ None일 땐 대입하지 않음
        req.latency_ms = latency_ms
    await req.save()

    pred: PredictionRecord = await PredictionRecord.create(
        request=req,
        output=output,
        score=score or {},
        meta={},
    )
    return req, pred


async def complete_request_err(*, request_id: str, error_code: str) -> RequestRecord:
    req = await RequestRecord.get(id=request_id)
    req.status = RequestStatus.ERR
    req.error_code = error_code
    await req.save()
    return req


async def create_feedback(
    *,
    request_id: str | None,
    prediction_id: str | None,
    user_id: str,
    rating: int | None,
    label: str | None,
    comment: str | None,
) -> FeedbackRecord:
    return await FeedbackRecord.create(
        request_id=request_id,
        prediction_id=prediction_id,
        user_id=user_id,
        rating=rating,
        label=label,
        comment=comment,
    )
