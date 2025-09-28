from __future__ import annotations

from tortoise.expressions import Q
from tortoise.queryset import QuerySet

from .models import Journal


async def create(
    *,
    user_id: str,
    title: str,
    content: str,
    mood: str | None,
    is_private: bool,
    tags: list[str] | None,
) -> Journal:
    return await Journal.create(
        user_id=user_id,
        title=title,
        content=content,
        mood=mood,
        is_private=is_private,
        tags=tags or [],
    )


async def get_by_id_for_user(*, journal_id: str, user_id: str) -> Journal | None:
    return await Journal.get_or_none(id=journal_id, user_id=user_id)


async def list_for_user(
    *,
    user_id: str,
    q: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Journal], int]:
    qs: QuerySet[Journal] = Journal.filter(user_id=user_id).order_by("-created_at")
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(content__icontains=q) | Q(mood__icontains=q))
    total = await qs.count()
    items = await qs.offset((page - 1) * page_size).limit(page_size)
    return list(items), total


async def update_for_user(
    *,
    journal_id: str,
    user_id: str,
    title: str | None = None,
    content: str | None = None,
    mood: str | None = None,
    is_private: bool | None = None,
    tags: list[str] | None = None,
) -> Journal | None:
    j = await Journal.get_or_none(id=journal_id, user_id=user_id)
    if not j:
        return None
    if title is not None:
        j.title = title
    if content is not None:
        j.content = content
    if mood is not None:
        j.mood = mood
    if is_private is not None:
        j.is_private = is_private
    if tags is not None:
        j.tags = tags
    await j.save()
    return j
