from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class JobCreateIn(BaseModel):
    dataset_id: str
    params: dict[str, Any] | None = None


class JobOut(BaseModel):
    id: str
    dataset_id: str
    status: str
    output: dict[str, Any] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
