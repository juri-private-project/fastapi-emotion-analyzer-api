from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class MessageCreateIn(BaseModel):
    session_id: str
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str
    meta: dict[str, Any] | None = None


class MessageOut(BaseModel):
    id: str
    session_id: str
    user_id: str
    role: str
    content: str
    meta: dict[str, Any] | None = None
    created_at: datetime
