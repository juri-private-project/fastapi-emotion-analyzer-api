from __future__ import annotations

from typing import Any

from tortoise.expressions import Q

from .models import JournalEntry


async def create_entry(
    *, user_id: str, title: str | None, body: str, tags: dict[str, Any]
) -> JournalEntry:
    return await JournalEntry.create(user_id=user_id, title=title, body=body, tags=tags or {})


async def list_entries(*, user_id: str, q: str | None, limit: int = 50) -> list[JournalEntry]:
    qs = JournalEntry.filter(user_id=user_id).order_by("-created_at").limit(limit)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(body__icontains=q))
    return await qs


async def get_entry(*, user_id: str, entry_id: str) -> JournalEntry | None:
    return await JournalEntry.get_or_none(id=entry_id, user_id=user_id)


async def delete_entry(*, user_id: str, entry_id: str) -> bool:
    item = await get_entry(user_id=user_id, entry_id=entry_id)
    if not item:
        return False
    await item.delete()
    return True
