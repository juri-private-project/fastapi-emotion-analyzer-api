# app/features/safety/router.py
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.auth import require_admin_or_manager

from .models import SafetyRule
from .schemas import SafetyRuleIn, SafetyRuleOut
from .service import create_rule, list_rules

router = APIRouter(prefix="/safety", tags=["safety"])

# Ruff B008 회피용 Query 싱글턴
Q_Q = Query(default=None)


def to_out(r: SafetyRule) -> SafetyRuleOut:
    return SafetyRuleOut(
        id=str(r.id),
        key=r.key,
        pattern=r.pattern,
        action=r.action,
        created_at=r.created_at,
    )


@router.post("", response_model=SafetyRuleOut, dependencies=[Depends(require_admin_or_manager)])
async def create_safety_rule(body: SafetyRuleIn):
    r = await create_rule(key=body.key, pattern=body.pattern, action=body.action)
    return to_out(r)


@router.get(
    "", response_model=list[SafetyRuleOut], dependencies=[Depends(require_admin_or_manager)]
)
async def list_safety_rules(q: str | None = Q_Q):
    rows = await list_rules(q=q)
    return [to_out(r) for r in rows]
