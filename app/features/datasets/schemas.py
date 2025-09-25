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
