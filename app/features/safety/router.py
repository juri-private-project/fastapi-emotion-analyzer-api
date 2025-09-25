from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query

from app.features.safety.schemas import SafetyCreateIn, SafetyOut

from .models import SafetyEvent

router = APIRouter(prefix="/safety", tags=["safety"])


def require_user_id(x_user_id: Annotated[str | None, Header(None)]) -> str:
    if not x_user_id:
        raise HTTPException(401, "X-User-Id header required")
    return x_user_id


def to_out(e: SafetyEvent) -> SafetyOut:
    return SafetyOut(
        id=str(e.id),
        user_id=e.user_id,
        severity=e.severity,
        label=e.label,
        context=e.context,
        created_at=e.created_at,
    )


@router.post("/events", response_model=SafetyOut)
async def create_event(
    body: SafetyCreateIn,
    user_id: Annotated[str, Depends(require_user_id)],
):
    e = await SafetyEvent.create(
        user_id=user_id,
        severity=body.severity,
        label=body.label,
        context=body.context or {},
    )
    return to_out(e)


@router.get("/events", response_model=list[SafetyOut])
async def list_events(
    user_id: Annotated[str, Depends(require_user_id)],
    severity: Annotated[str | None, Query(pattern="^(low|medium|high)$")] = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
):
    qs = SafetyEvent.filter(user_id=user_id)
    if severity:
        qs = qs.filter(severity=severity)
    rows = await qs.order_by("-created_at").limit(limit)
    return [to_out(r) for r in rows]
