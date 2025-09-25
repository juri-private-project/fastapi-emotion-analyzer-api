from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from tortoise.expressions import Q

from app.features.journaling.schemas import JournalCreateIn, JournalOut

from .models import JournalEntry

router = APIRouter(prefix="/journal", tags=["journal"])


def require_user_id(x_user_id: Annotated[str | None, Header(None)]) -> str:
    if not x_user_id:
        raise HTTPException(401, "X-User-Id header required")
    return x_user_id


def to_out(j: JournalEntry) -> JournalOut:
    return JournalOut(
        id=str(j.id),
        user_id=j.user_id,
        title=j.title,
        body=j.body,
        tags=j.tags,
        created_at=j.created_at,
    )


@router.post("", response_model=JournalOut)
async def create_journal(
    body: JournalCreateIn,
    user_id: Annotated[str, Depends(require_user_id)],
):
    j = await JournalEntry.create(user_id=user_id, title=body.title, body=body.body, tags=body.tags)
    return to_out(j)


@router.get("", response_model=list[JournalOut])
async def list_journals(
    user_id: Annotated[str, Depends(require_user_id)],
    q: Annotated[str | None, Query(description="제목/본문 부분일치")] = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 50,
):
    qs = JournalEntry.filter(user_id=user_id).order_by("-created_at").limit(limit)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(body__icontains=q))
    rows = await qs
    return [to_out(r) for r in rows]


@router.get("/{entry_id}", response_model=JournalOut)
async def get_journal(
    entry_id: str,
    user_id: Annotated[str, Depends(require_user_id)],
):
    j = await JournalEntry.get_or_none(id=entry_id, user_id=user_id)
    if not j:
        raise HTTPException(404, "not_found")
    return to_out(j)


@router.delete("/{entry_id}")
async def delete_journal(
    entry_id: str,
    user_id: Annotated[str, Depends(require_user_id)],
):
    j = await JournalEntry.get_or_none(id=entry_id, user_id=user_id)
    if not j:
        raise HTTPException(404, "not_found")
    await j.delete()
    return {"ok": True}
