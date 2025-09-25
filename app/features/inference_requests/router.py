from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter

from .repository import get_feedback_by_id
from .schemas import FeedbackIn, FeedbackOut, InferenceIn, InferenceOut
from .service import run_inference, submit_feedback

router = APIRouter(prefix="/inference", tags=["inference"])


@router.post("", response_model=InferenceOut)
async def inference(body: InferenceIn):
    req_id, status, output, latency_ms, error_code = await run_inference(
        user_id=body.user_id,
        model_name=body.model_name,
        model_version=body.model_version,
        input_meta=body.input_meta,
    )
    return InferenceOut(
        request_id=req_id,
        status=status,
        output=output,
        latency_ms=latency_ms,
        error_code=error_code,
    )


@router.post("/feedback", response_model=FeedbackOut)
async def feedback(body: FeedbackIn):
    fid = await submit_feedback(
        request_id=body.request_id,
        prediction_id=body.prediction_id,
        user_id=body.user_id,
        rating=body.rating,
        label=body.label,
        comment=body.comment,
    )
    fb = await get_feedback_by_id(fid)
    # fb가 없을 리는 거의 없지만, 방어적으로 현재 시간을 대체값으로 사용
    created = fb.created_at if fb else datetime.utcnow()
    return FeedbackOut(id=fid, created_at=created)
