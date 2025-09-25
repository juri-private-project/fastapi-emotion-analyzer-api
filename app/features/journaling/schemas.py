from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class JournalCreateIn(BaseModel):
    title: str | None = None
    body: str
    tags: dict[str, Any] = Field(default_factory=dict)


class JournalOut(BaseModel):
    id: str
    user_id: str
    title: str | None = None
    body: str
    tags: dict[str, Any]
    created_at: datetime
