from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query

from app.core.auth import require_admin_or_manager

from .schemas import AuditOut, RequestRowOut, TimeseriesOut
from .service import get_recent_audit, get_requests_rows, get_timeseries

router = APIRouter(prefix="/monitoring", tags=["monitoring"])

# Ruff B008 회피용 싱글턴
BUCKET_Q = Query(default="hour", pattern="^(hour|day)$")
START_Q: datetime | None = None
END_Q: datetime | None = None
MODEL_Q: str | None = None
LIMIT_Q = Query(default=200, ge=1, le=1000)


@router.get(
    "/timeseries",
    response_model=list[TimeseriesOut],
    dependencies=[Depends(require_admin_or_manager)],
)
async def timeseries(
    bucket: str = BUCKET_Q,
    start: datetime | None = START_Q,
    end: datetime | None = END_Q,
    model: str | None = MODEL_Q,
):
    rows = await get_timeseries(start=start, end=end, model=model, bucket=bucket)
    return rows


@router.get(
    "/requests",
    response_model=list[RequestRowOut],
    dependencies=[Depends(require_admin_or_manager)],
)
async def requests_view(
    start: datetime | None = START_Q,
    end: datetime | None = END_Q,
    model: str | None = MODEL_Q,
):
    # ✅ 키워드 인자로 호출
    rows = await get_requests_rows(start=start, end=end, model=model)
    return rows


@router.get(
    "/audit",
    response_model=list[AuditOut],
    dependencies=[Depends(require_admin_or_manager)],
)
async def recent_audit(limit: int = LIMIT_Q):
    rows = await get_recent_audit(limit=limit)  # ✅ 키워드 인자
    return rows
