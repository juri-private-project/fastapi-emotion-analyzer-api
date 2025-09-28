from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Path, Query

from app.core.auth import CurrentUser

from .models import Journal
from .schemas import JournalCreateIn, JournalOut, JournalUpdateIn
from .service import (
    create_journal,
    get_journal,
    list_journals,
    update_journal,
)

router = APIRouter(prefix="/journals", tags=["journaling"])

# Ruff B008 회피용(Query 싱글턴)
Q_Q = Query(default=None)
PAGE_Q = Query(default=1, ge=1)
PAGE_SIZE_Q = Query(default=20, ge=1, le=100)


def to_out(j: Journal) -> JournalOut:
    # Tortoise 모델의 FK 암시 컬럼(user_id)을 mypy가 모름 → getattr로 안전 접근
    uid_any: Any = getattr(j, "user_id", None)
    uid: str = str(uid_any) if uid_any is not None else ""
    return JournalOut(
        id=str(j.id),
        user_id=uid,
        title=j.title,
        content=j.content,
        mood=j.mood,
        is_private=j.is_private,
        tags=j.tags or [],
        created_at=j.created_at,
        updated_at=j.updated_at,
    )


@router.post("", response_model=JournalOut)
async def create_api(user: CurrentUser, body: JournalCreateIn):
    j = await create_journal(
        user_id=str(user.id),
        title=body.title,
        content=body.content,
        mood=body.mood,
        is_private=body.is_private,
        tags=body.tags,
    )
    return to_out(j)


@router.get("/{journal_id}", response_model=JournalOut)
async def get_api(
    user: CurrentUser,
    journal_id: str = Path(..., description="Journal ID"),
):
    j = await get_journal(user_id=str(user.id), journal_id=journal_id)
    if not j:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="journal_not_found")
    return to_out(j)


@router.get("", response_model=list[JournalOut])
async def list_api(
    user: CurrentUser,
    q: str | None = Q_Q,
    page: int = PAGE_Q,
    page_size: int = PAGE_SIZE_Q,
):
    items, _total = await list_journals(
        user_id=str(user.id),
        q=q,
        page=page,
        page_size=page_size,
    )
    return [to_out(j) for j in items]


@router.patch("/{journal_id}", response_model=JournalOut)
async def update_api(
    body: JournalUpdateIn,
    user: CurrentUser,
    journal_id: str = Path(..., description="Journal ID"),
):
    j = await update_journal(
        user_id=str(user.id),
        journal_id=journal_id,
        title=body.title,
        content=body.content,
        mood=body.mood,
        is_private=body.is_private,
        tags=body.tags,
    )
    if not j:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="journal_not_found")
    return to_out(j)
