from __future__ import annotations

from . import repository as repo
from .models import Journal


async def create_journal(
    *,
    user_id: str,
    title: str,
    content: str,
    mood: str | None,
    is_private: bool,
    tags: list[str] | None,
) -> Journal:
    return await repo.create(
        user_id=user_id,
        title=title,
        content=content,
        mood=mood,
        is_private=is_private,
        tags=tags,
    )


async def get_journal(*, user_id: str, journal_id: str) -> Journal | None:
    return await repo.get_by_id_for_user(journal_id=journal_id, user_id=user_id)


async def list_journals(
    *,
    user_id: str,
    q: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Journal], int]:
    return await repo.list_for_user(user_id=user_id, q=q, page=page, page_size=page_size)


async def update_journal(
    *,
    user_id: str,
    journal_id: str,
    title: str | None = None,
    content: str | None = None,
    mood: str | None = None,
    is_private: bool | None = None,
    tags: list[str] | None = None,
) -> Journal | None:
    return await repo.update_for_user(
        journal_id=journal_id,
        user_id=user_id,
        title=title,
        content=content,
        mood=mood,
        is_private=is_private,
        tags=tags,
    )
