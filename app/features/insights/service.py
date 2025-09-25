from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta
from typing import Any

from .models import InsightRecord


async def create_insight(
    *,
    user_id: str,
    source: str,  # "message" | "journal"
    source_id: str,
    sentiment: str | None,
    topics: dict[str, float],
    triggers: dict[str, Any] | None,
) -> InsightRecord:
    return await InsightRecord.create(
        user_id=user_id,
        source=source,
        source_id=source_id,
        sentiment=sentiment,
        topics=topics or {},
        triggers=triggers or None,
    )


async def list_insights(
    *, user_id: str, since: datetime | None = None, limit: int = 200
) -> list[InsightRecord]:
    qs = InsightRecord.filter(user_id=user_id)
    if since:
        qs = qs.filter(created_at__gte=since)
    return await qs.order_by("-created_at").limit(limit)


async def summary(*, user_id: str, window_days: int = 30) -> dict[str, Any]:
    since = datetime.utcnow() - timedelta(days=window_days)
    rows = await InsightRecord.filter(user_id=user_id, created_at__gte=since).all()

    sentiments = Counter((r.sentiment or "unknown") for r in rows)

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
        "sentiments": dict(sentiments),
        "top_topics": topic_counter.most_common(10),
        "window_days": window_days,
    }
