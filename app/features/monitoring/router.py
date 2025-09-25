from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Query

from .repository import fetch_recent_audit, fetch_requests, fetch_timeseries

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


def _p95(values: list[int]) -> int:
    if not values:
        return 0
    values = sorted(values)
    k = int(round(0.95 * (len(values) - 1)))
    return values[k]


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    ok = sum(1 for r in rows if (r.get("status") or "").upper() == "OK")
    err = sum(1 for r in rows if (r.get("status") or "").upper() == "ERR")
    latencies = [int(r["latency_ms"]) for r in rows if r.get("latency_ms") is not None]
    usage_in = sum(int(r.get("usage_in", 0) or 0) for r in rows)
    usage_out = sum(int(r.get("usage_out", 0) or 0) for r in rows)
    return {
        "total": total,
        "ok": ok,
        "error": err,
        "avg_latency_ms": (sum(latencies) / len(latencies)) if latencies else 0,
        "p95_latency_ms": _p95(latencies) if latencies else 0,
        "tokens_in": usage_in,
        "tokens_out": usage_out,
    }


@router.get("/requests/summary")
async def requests_summary(
    start: Annotated[datetime | None, Query(description="포함-이상(UTC)")] = None,
    end: Annotated[datetime | None, Query(description="미만(UTC)")] = None,
    model: Annotated[str | None, Query(description="model_name")] = None,
):
    rows = await fetch_requests(start, end, model)
    return _summary(rows)


@router.get("/requests/timeseries")
async def requests_timeseries(
    bucket: Annotated[str, Query(pattern="^(hour|day)$")] = "hour",
    start: Annotated[datetime | None, Query()] = None,
    end: Annotated[datetime | None, Query()] = None,
    model: Annotated[str | None, Query()] = None,
):
    return await fetch_timeseries(start, end, model, bucket)


@router.get("/audit/recent")
async def audit_recent(limit: Annotated[int, Query(ge=1, le=1000)] = 200):
    return await fetch_recent_audit(limit=limit)
