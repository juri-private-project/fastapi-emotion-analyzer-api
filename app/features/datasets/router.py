# app/features/datasets/router.py
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.auth import CurrentUser, require_admin_or_manager

from .models import Dataset
from .schemas import DatasetCreateIn, DatasetOut, PresignIn, PresignOut
from .service import create_dataset as svc_create_dataset
from .service import create_presign_put_url_for_owner
from .service import list_datasets as svc_list_datasets

router = APIRouter(prefix="/datasets", tags=["datasets"])

# 공통 쿼리 파라미터 기본값(재사용)
PAGE_Q = Query(default=1, ge=1)  # 페이지 번호(1부터)
PAGE_SIZE_Q = Query(default=20, ge=1, le=100)  # 페이지 크기
Q_Q = Query(default=None)  # 검색어(부분일치 등 서비스 쪽 정책)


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


# ─────────────────────────────────────────────────────────────
# GET /datasets
# - 데이터셋 목록 조회(관리자/매니저 전용)
# - 쿼리:
#   · q: 검색어(선택)
#   · mine: 내 소유만 필터링(선택, 기본 False)
#   · page / page_size: 페이지네이션
# - 권한: require_admin_or_manager
# ─────────────────────────────────────────────────────────────
@router.get("", response_model=list[DatasetOut], dependencies=[Depends(require_admin_or_manager)])
async def list_api(
    user: CurrentUser,  # 현재 사용자 컨텍스트(권한 판단 및 mine 필터에 사용)
    q: str | None = Q_Q,
    mine: bool = Query(False),
    page: int = PAGE_Q,
    page_size: int = PAGE_SIZE_Q,
):
    owner_id = str(user.id) if mine else None
    items, _total = await svc_list_datasets(owner_id=owner_id, q=q, page=page, page_size=page_size)
    return [to_out(x) for x in items]


# ─────────────────────────────────────────────────────────────
# POST /datasets
# - 새 데이터셋 메타 등록(스토리지 업로드 이전/이후 모두 가능; 정책은 서비스에서 통일)
# - 바디: DatasetCreateIn(name, version, storage_url, size_bytes, description, stats)
# ─────────────────────────────────────────────────────────────
@router.post("", response_model=DatasetOut)
async def create_api(user: CurrentUser, body: DatasetCreateIn):
    rec = await svc_create_dataset(owner_id=str(user.id), **body.model_dump())
    return to_out(rec)


# ─────────────────────────────────────────────────────────────
# POST /datasets/presign
# - 업로드용 Pre-signed PUT URL 발급
# - 바디: PresignIn(object_name, content_type, expires_in)
#   · object_name: 버킷 내 경로(예: "datasets/{uuid}/raw.csv")
#   · content_type: 업로드 파일 MIME
#   · expires_in: URL 만료(초)
# - 응답: PresignOut(url, fields 등; 현재 구현은 단순 PUT URL/헤더)
# ─────────────────────────────────────────────────────────────
@router.post("/presign", response_model=PresignOut)
async def presign(user: CurrentUser, body: PresignIn):
    res = await create_presign_put_url_for_owner(
        owner_id=str(user.id_bin_hex),
        object_name=body.object_name,
        content_type=body.content_type,
        expires_in=body.expires_in,
    )
    return PresignOut(**res)
