from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DatasetCreateIn(BaseModel):
    name: str
    version: str
    storage_url: str
    size_bytes: int | None = None
    description: str | None = None
    stats: dict[str, Any] = Field(default_factory=dict)
    owner_id: str


class DatasetOut(BaseModel):
    id: str
    name: str
    version: str
    storage_url: str
    size_bytes: int | None = None
    description: str | None = None
    stats: dict[str, Any]
    owner_id: str
    created_at: datetime
    updated_at: datetime


class PresignIn(BaseModel):
    object_name: str = Field(..., description="저장할 객체 키(파일명 포함). 예: raw/abc.json")
    content_type: str = Field(..., description="업로드할 파일의 MIME 타입")
    expires_in: int = Field(900, ge=60, le=3600, description="URL 만료(초). 기본 900초")


class PresignOut(BaseModel):
    url: str
    key: str
    expires_in: int
