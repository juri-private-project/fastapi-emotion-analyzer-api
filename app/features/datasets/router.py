from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.auth import CurrentUser, require_admin_or_manager

from .models import Dataset
from .schemas import DatasetCreateIn, DatasetOut, PresignIn, PresignOut
from .service import (
    create_dataset as svc_create_dataset,
)
from .service import (
    create_presign_put_url_for_owner,
)
from .service import (
    list_datasets as svc_list_datasets,
)

router = APIRouter(prefix="/datasets", tags=["datasets"])

# Ruff B008 회피용
PAGE_Q = Query(default=1, ge=1)
PAGE_SIZE_Q = Query(default=20, ge=1, le=100)
Q_Q = Query(default=None)


def to_out(d: Dataset) -> DatasetOut:
    return DatasetOut(
        id=str(d.id),
        name=d.name,
        version=d.version,
        storage_url=d.storage_url,
        size_bytes=d.size_bytes,
        description=d.description,
        stats=d.stats,
        owner_id=str(d.owner_id),
        created_at=d.created_at,
        updated_at=d.updated_at,
    )


@router.get("", response_model=list[DatasetOut], dependencies=[Depends(require_admin_or_manager)])
async def list_api(
    user: CurrentUser,
    q: str | None = Q_Q,
    mine: bool = Query(False),
    page: int = PAGE_Q,
    page_size: int = PAGE_SIZE_Q,
):
    owner_id = str(user.id) if mine else None
    items, _total = await svc_list_datasets(owner_id=owner_id, q=q, page=page, page_size=page_size)
    return [to_out(x) for x in items]


@router.post("", response_model=DatasetOut, dependencies=[Depends(require_admin_or_manager)])
async def create_api(user: CurrentUser, body: DatasetCreateIn):
    # ✅ Pydantic 모델을 그대로 ** 언패킹하지 말고 model_dump() 사용
    rec = await svc_create_dataset(owner_id=str(user.id), **body.model_dump())
    return to_out(rec)


@router.post(
    "/presign", response_model=PresignOut, dependencies=[Depends(require_admin_or_manager)]
)
async def presign(user: CurrentUser, body: PresignIn):
    res = await create_presign_put_url_for_owner(
        owner_id=str(user.id),
        object_name=body.object_name,
        content_type=body.content_type,
        expires_in=body.expires_in,
    )
    # 서비스는 dict 반환 → 여기서 스키마로 래핑
    return PresignOut(**res)
