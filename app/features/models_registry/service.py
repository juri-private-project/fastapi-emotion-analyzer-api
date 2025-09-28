from __future__ import annotations

from . import repository as repo
from .models import ModelRecord, ModelStatus


async def register_model(
    *,
    name: str,
    version: str,
    artifact_url: str,
    status: ModelStatus,
    owner_id: str | None = None,
    description: str | None = None,
    tags: dict | None = None,
) -> ModelRecord:
    return await repo.create(
        name=name,
        version=version,
        artifact_url=artifact_url,
        status=status,
        owner_id=owner_id,
        description=description,
        tags=tags or {},
    )


async def list_models(
    *,
    name: str | None = None,
    status: ModelStatus | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[ModelRecord], int]:
    # repository가 (items, total) 튜플을 반환하도록 맞춤
    return await repo.list_models(name=name, status=status, page=page, page_size=page_size)


async def activate_model(*, target_id: str) -> tuple[str, str]:
    return await repo.activate(target_id=target_id)
