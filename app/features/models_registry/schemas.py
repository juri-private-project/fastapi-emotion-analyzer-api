from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ModelCreateIn(BaseModel):
    name: str
    version: str
    artifact_url: str
    description: str | None = None
    tags: dict[str, Any] = Field(default_factory=dict)
    owner_id: str | None = None


class ModelOut(BaseModel):
    id: str
    name: str
    version: str
    artifact_url: str
    status: str
    description: str | None = None
    tags: dict[str, Any]
    owner_id: str | None
    created_at: datetime
    updated_at: datetime
