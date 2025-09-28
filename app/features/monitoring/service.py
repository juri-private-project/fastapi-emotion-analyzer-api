from __future__ import annotations

from datetime import datetime
from typing import Any

from . import repository as repo


# ─────────────────────────────────────────────────────────────
# Timeseries
# ─────────────────────────────────────────────────────────────
async def get_timeseries(
    *,
    start: datetime | None,
    end: datetime | None,
    model: str | None,
    bucket: str = "hour",
) -> list[dict[str, Any]]:
    """
    시간 버킷(hour/day) 별 집계(건수, OK 건수, 평균 지연)
    """
    return await repo.fetch_timeseries(start=start, end=end, model=model, bucket=bucket)


# ─────────────────────────────────────────────────────────────
# Request rows
# ─────────────────────────────────────────────────────────────
async def get_requests_rows(
    *,
    start: datetime | None,
    end: datetime | None,
    model: str | None,
) -> list[dict[str, Any]]:
    """
    최근 요청 목록(최대 5000건)
    """
    return await repo.fetch_requests(start=start, end=end, model=model)


# ─────────────────────────────────────────────────────────────
# Recent audit
# ─────────────────────────────────────────────────────────────
async def get_recent_audit(limit: int = 200) -> list[dict[str, Any]]:
    """
    감사 로그 최근 N건
    """
    return await repo.fetch_recent_audit(limit=limit)


__all__ = ["get_timeseries", "get_requests_rows", "get_recent_audit"]
