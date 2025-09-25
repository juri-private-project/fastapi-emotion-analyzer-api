from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.core.storage import create_presign_put_url

from .schemas import DatasetCreateIn, DatasetOut
from .service import create_dataset, list_datasets

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post("", response_model=DatasetOut)
async def create_endpoint(body: DatasetCreateIn):
    d = await create_dataset(**body.dict())
    return DatasetOut(**d.__dict__)


@router.get("", response_model=list[DatasetOut])
async def list_endpoint(owner_id: str, limit: Annotated[int, Query(ge=1, le=1000)] = 100):
    rows = await list_datasets(owner_id=owner_id, limit=limit)
    return [DatasetOut(**r.__dict__) for r in rows]


class PresignIn(BaseModel):
    filename: str
    content_type: str = "application/octet-stream"
    prefix: str | None = "uploads"  # 선택: 키 접두사


class PresignOut(BaseModel):
    url: str
    method: str
    headers: dict[str, str]
    bucket: str
    key: str
    expires_in: int


@router.post("/upload-url", response_model=PresignOut)
async def create_upload_url(body: PresignIn):
    # 키 구성: <prefix>/<yyyy>/<mm>/<dd>/<uuid>-<filename>
    from datetime import datetime
    from uuid import uuid4

    today = datetime.utcnow()
    key = f"{body.prefix or 'uploads'}/{today:%Y/%m/%d}/{uuid4()}-{body.filename}"
    presign = create_presign_put_url(key=key, content_type=body.content_type, expires_seconds=3600)
    return PresignOut(**presign)
