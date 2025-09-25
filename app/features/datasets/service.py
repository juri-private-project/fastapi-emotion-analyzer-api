from __future__ import annotations

from typing import NotRequired, TypedDict, Unpack

from .models import Dataset
from .repository import create as repo_create
from .repository import list_by_owner as repo_list


class DatasetCreateData(TypedDict):
    name: str
    version: str
    storage_url: str
    owner_id: str
    size_bytes: NotRequired[int | None]
    description: NotRequired[str | None]
    stats: NotRequired[dict[str, object]]


async def create_dataset(**data: Unpack[DatasetCreateData]) -> Dataset:
    return await repo_create(**data)


async def list_datasets(owner_id: str, limit: int = 100) -> list[Dataset]:
    return await repo_list(owner_id, limit)
