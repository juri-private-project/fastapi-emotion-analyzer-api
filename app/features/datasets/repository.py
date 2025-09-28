from __future__ import annotations

from typing import Unpack

from tortoise.expressions import Q
from tortoise.queryset import QuerySet
from typing_extensions import TypedDict

from .models import Dataset


# ── TypedDict: 필수 + 선택 필드를 하나로 합치기 ─────────────────────
class _DatasetCreateRequired(TypedDict):
    name: str
    version: str
    storage_url: str
    owner_id: str


class _DatasetCreateOptional(TypedDict, total=False):
    size_bytes: int
    description: str
    stats: dict


class DatasetCreateData(_DatasetCreateRequired, _DatasetCreateOptional):
    """create() / service.create_dataset() 에서 사용하는 단일 TypedDict"""

    pass


async def create(**data: Unpack[DatasetCreateData]) -> Dataset:
    return await Dataset.create(**data)


async def get_by_id(dataset_id: str) -> Dataset | None:
    return await Dataset.get_or_none(id=dataset_id)


async def list_datasets(
    *,
    owner_id: str | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Dataset], int]:
    qs: QuerySet[Dataset] = Dataset.all().order_by("-created_at")
    if owner_id:
        qs = qs.filter(owner_id=owner_id)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
    total = await qs.count()
    rows = await qs.offset((page - 1) * page_size).limit(page_size)
    return list(rows), total
