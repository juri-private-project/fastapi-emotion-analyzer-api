from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.auth import CurrentUser

from .schemas import InsightOut
from .service import list_insights_for_user

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("", response_model=list[InsightOut])
async def my_insights(user: CurrentUser, limit: int = Query(100, ge=1, le=1000)):
    return await list_insights_for_user(user_id=str(user.id), limit=limit)
