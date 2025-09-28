# app/features/datasets/service.py
from __future__ import annotations

import re
from typing import Any, Unpack

from app.core.storage import create_presign_put_url  # 공통 프리사인 헬퍼 사용

from . import repository as repo
from .models import Dataset
from .repository import DatasetCreateData

# 허용 문자만 남기고 나머지는 '_' 치환
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _safe_object_name(name: str) -> str:
    r"""
    업로드 파일명 안전화:
    - 경로 구분자(/, \) 제거 및 역참조(..) 차단
    - 허용되지 않은 문자는 '_'로 치환
    - 앞/뒤 공백·점 제거
    """
    base = name.replace("\\", "/").split("/")[-1]
    if base in ("", ".", ".."):
        base = "upload.bin"
    base = _SAFE_NAME_RE.sub("_", base).strip(" .")
    return base or "upload.bin"


# ─────────────────────────────────────────────────────────────
# Dataset CRUD
# ─────────────────────────────────────────────────────────────
async def create_dataset(**data: Unpack[DatasetCreateData]) -> Dataset:
    """
    라우터에서 body.model_dump() → **data 로 들어오는 것을 가정.
    """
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


# ─────────────────────────────────────────────────────────────
# Presigned PUT URL
# ─────────────────────────────────────────────────────────────
async def create_presign_put_url_for_owner(
    *,
    owner_id: str,
    object_name: str,
    content_type: str,
    expires_in: int = 900,
) -> dict[str, Any]:
    """
    소유자별 업로드 경로로 Presigned PUT URL 발급.
    반환 예:
    {
      "url": "...",
      "method": "PUT",
      "headers": {"Content-Type": "..."},
      "bucket": "...",
      "key": "uploads/<owner_id>/<safe_name>",
      "expires_in": 900
    }
    """
    print(
        f"create_presign_put_url_for_owner: owner_id={owner_id}, object_name={object_name}, content_type={content_type}, expires_in={expires_in}"
    )
    safe_name = _safe_object_name(object_name)
    key = f"uploads/{owner_id}/{safe_name}"
    print(f"Safe object key: {key}")
    # core.storage의 공통 헬퍼가 만료/헤더/버킷 포함해서 dict 반환
    out = create_presign_put_url(
        key=key,
        content_type=content_type,
        expires_seconds=expires_in,
    )
    print(f"Presign output: {out}")
    # 안전장치(이미 포함되어 있어도 setdefault로 덮어쓰지 않음)
    out.setdefault("method", "PUT")
    out.setdefault("headers", {"Content-Type": content_type})
    out.setdefault("key", key)
    out.setdefault("expires_in", expires_in)
    return out
