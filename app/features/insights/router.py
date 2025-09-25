# app/features/insights/router.py
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel

from .models import InsightRecord

router = APIRouter(prefix="/insights", tags=["insights"])


def require_user_id(x_user_id: Annotated[str | None, Header(None)]) -> str:
    if not x_user_id:
        raise HTTPException(401, "X-User-Id header required")
    return x_user_id


class InsightOut(BaseModel):
    id: str
    user_id: str
    source: str
    source_id: str
    sentiment: str | None = None
    topics: dict[str, float]
    triggers: dict[str, Any] | None = None
    created_at: datetime


def to_out(i: InsightRecord) -> InsightOut:
    return InsightOut(
        id=str(i.id),
        user_id=i.user_id,
        source=i.source,
        source_id=i.source_id,
        sentiment=i.sentiment,
        topics=i.topics,
        triggers=i.triggers,
        created_at=i.created_at,
    )


@router.get("", response_model=list[InsightOut])
async def list_insights(
    user_id: Annotated[str, Depends(require_user_id)],
    window_days: Annotated[int, Query(ge=1, le=365)] = 30,
    limit: Annotated[int, Query(ge=1, le=2000)] = 200,
):
    since = datetime.utcnow() - timedelta(days=window_days)
    rows = (
        await InsightRecord.filter(user_id=user_id, created_at__gte=since)
        .order_by("-created_at")
        .limit(limit)
    )
    return [to_out(r) for r in rows]


@router.get("/summary")
async def insights_summary(
    user_id: Annotated[str, Depends(require_user_id)],
    window_days: Annotated[int, Query(ge=1, le=365)] = 30,
):
    since = datetime.utcnow() - timedelta(days=window_days)
    rows = await InsightRecord.filter(user_id=user_id, created_at__gte=since).all()

    # sentiment 분포
    counts = Counter((r.sentiment or "unknown") for r in rows)
    # top-N topics
    topic_counter: Counter[str] = Counter()
    for r in rows:
        for k, v in (r.topics or {}).items():
            try:
                if float(v) > 0:
                    topic_counter[k] += 1
            except Exception:
                continue

    return {
        "total": len(rows),
        "sentiments": counts,
        "top_topics": topic_counter.most_common(10),
        "window_days": window_days,
    }
