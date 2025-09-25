from __future__ import annotations

from typing import Any

from .models import SafetyEvent


async def create_event(
    *, user_id: str, severity: str, label: str, context: dict[str, Any] | None
) -> SafetyEvent:
    return await SafetyEvent.create(
        user_id=user_id, severity=severity, label=label, context=context or {}
    )


async def list_events(
    *, user_id: str, severity: str | None = None, limit: int = 100
) -> list[SafetyEvent]:
    qs = SafetyEvent.filter(user_id=user_id)
    if severity:
        qs = qs.filter(severity=severity)
    return await qs.order_by("-created_at").limit(limit)
