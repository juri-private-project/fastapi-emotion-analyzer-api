from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SafetyCreateIn(BaseModel):
    severity: str = Field(..., pattern="^(low|medium|high)$")
    label: str
    context: dict[str, Any] | None = None


class SafetyOut(BaseModel):
    id: str
    user_id: str
    severity: str
    label: str
    context: dict[str, Any] | None = None
    created_at: datetime
