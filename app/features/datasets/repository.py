from __future__ import annotations

from typing import NotRequired, TypedDict, Unpack

from .models import Dataset


class DatasetCreateData(TypedDict):
    name: str
    version: str
    storage_url: str
    owner_id: str
    size_bytes: NotRequired[int | None]
    description: NotRequired[str | None]
    stats: NotRequired[dict[str, object]]


async def create(**data: Unpack[DatasetCreateData]) -> Dataset:
    return await Dataset.create(**data)


async def list_by_owner(owner_id: str, limit: int = 100) -> list[Dataset]:
    return await Dataset.filter(owner_id=owner_id).order_by("-created_at").limit(limit)
