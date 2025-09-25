from __future__ import annotations

from datetime import datetime
from typing import Any

from app.features.inference_requests.models import RequestRecord
from app.features.monitoring.models import AuditLogRecord


async def fetch_requests(
    start: datetime | None, end: datetime | None, model: str | None
) -> list[dict[str, Any]]:
    qs = RequestRecord.all()
    if start:
        qs = qs.filter(created_at__gte=start)
    if end:
        qs = qs.filter(created_at__lt=end)
    if model:
        qs = qs.filter(model_name=model)
    rows: list[dict[str, Any]] = await (
        qs.order_by("-created_at")
        .limit(5000)
        .values(
            "id", "user_id", "model_name", "model_version", "latency_ms", "status", "created_at"
        )
    )
    for r in rows:
        r.setdefault("usage_in", 0)
        r.setdefault("usage_out", 0)
    return rows


async def fetch_timeseries(
    start: datetime | None, end: datetime | None, model: str | None, bucket: str = "hour"
) -> list[dict[str, Any]]:
    fmt = "%Y-%m-%d %H:00:00" if bucket == "hour" else "%Y-%m-%d 00:00:00"
    sql = f"""
    SELECT
      DATE_FORMAT(created_at, '{fmt}') AS ts,
      COUNT(*) AS cnt,
      SUM(CASE WHEN status='OK' THEN 1 ELSE 0 END) AS ok_cnt,
      AVG(latency_ms) AS avg_latency
    FROM inference_requests
    WHERE (%s IS NULL OR created_at >= %s)
      AND (%s IS NULL OR created_at <  %s)
      AND (%s IS NULL OR model_name =  %s)
    GROUP BY DATE_FORMAT(created_at, '{fmt}')
    ORDER BY ts ASC
    LIMIT 1000
    """
    args: list[Any] = [start, start, end, end, model, model]
    conn = RequestRecord._meta.db
    rows: list[dict[str, Any]] = await conn.execute_query_dict(sql, args)
    for r in rows:
        r["cnt"] = int(r.get("cnt", 0) or 0)
        r["ok_cnt"] = int(r.get("ok_cnt", 0) or 0)
        r["avg_latency"] = float(r.get("avg_latency") or 0.0)
    return rows


async def fetch_recent_audit(limit: int = 200) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = await (
        AuditLogRecord.all()
        .order_by("-created_at")
        .limit(limit)
        .values("id", "actor_id", "action", "resource", "ip", "ua", "result", "created_at")
    )
    return rows
