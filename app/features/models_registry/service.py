from __future__ import annotations

from typing import NotRequired, TypedDict, Unpack

from . import repository as repo
from .models import ModelRecord, ModelStatus


class ModelCreateData(TypedDict):
    name: str
    version: str
    artifact_url: str
    description: NotRequired[str | None]
    tags: NotRequired[dict[str, object]]
    owner_id: NotRequired[str | None]


async def register_model(**data: Unpack[ModelCreateData]) -> ModelRecord:
    return await repo.create(**data)


async def activate_model(model_id: str) -> tuple[str, str]:
    return await repo.activate(model_id)


async def list_models(
    name: str | None = None, status: str | None = None, limit: int = 100
) -> list[ModelRecord]:
    st = ModelStatus(status) if status else None
    return await repo.list_models(name=name, status=st, limit=limit)
