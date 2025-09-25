from __future__ import annotations

from typing import NotRequired, TypedDict, Unpack

from tortoise.transactions import in_transaction

from .models import ModelRecord, ModelStatus


class ModelCreateData(TypedDict):
    name: str
    version: str
    artifact_url: str
    description: NotRequired[str | None]
    tags: NotRequired[dict[str, object]]
    owner_id: NotRequired[str | None]


async def create(**data: Unpack[ModelCreateData]) -> ModelRecord:
    return await ModelRecord.create(**data)


async def get_by_id(model_id: str) -> ModelRecord | None:
    return await ModelRecord.get_or_none(id=model_id)


async def get_active_by_name(name: str) -> ModelRecord | None:
    return await ModelRecord.get_or_none(name=name, status=ModelStatus.active)


async def list_models(
    name: str | None = None, status: ModelStatus | None = None, limit: int = 100
) -> list[ModelRecord]:
    qs = ModelRecord.all().order_by("-created_at").limit(limit)
    if name:
        qs = qs.filter(name=name)
    if status:
        qs = qs.filter(status=status)
    return await qs


async def activate(target_id: str) -> tuple[str, str]:
    target = await ModelRecord.get_or_none(id=target_id)
    if not target:
        raise ValueError("model_not_found")
    async with in_transaction() as conn:
        await (
            ModelRecord.filter(name=target.name, status=ModelStatus.active)
            .using_db(conn)
            .update(status=ModelStatus.inactive)
        )
        await ModelRecord.filter(id=target.id).using_db(conn).update(status=ModelStatus.active)
    return target.name, str(target.id)
