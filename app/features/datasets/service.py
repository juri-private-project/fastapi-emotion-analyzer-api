# app/features/datasets/service.py
from __future__ import annotations

from typing import Unpack

from app.core.storage import S3_BUCKET, get_s3_client

from . import repository as repo
from .models import Dataset
from .repository import DatasetCreateData  # ✅ 단일 TypedDict만 사용


async def create_dataset(**data: Unpack[DatasetCreateData]) -> Dataset:
    # 라우터: owner_id=str(user.id), **body.model_dump()
    return await repo.create(**data)


async def get_dataset(dataset_id: str) -> Dataset | None:
    return await repo.get_by_id(dataset_id)


async def list_datasets(
    *,
    owner_id: str | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Dataset], int]:
    return await repo.list_datasets(owner_id=owner_id, q=q, page=page, page_size=page_size)


async def create_presign_put_url_for_owner(
    *,
    owner_id: str,
    object_name: str,
    content_type: str,
    expires_in: int = 900,
) -> dict:
    key = f"uploads/{owner_id}/{object_name}"
    s3 = get_s3_client()
    url = s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": S3_BUCKET, "Key": key, "ContentType": content_type},
        ExpiresIn=expires_in,
    )
    return {"url": url, "key": key, "expires_in": expires_in}
