from datetime import datetime
from typing import Any

from pydantic import BaseModel


class InsightOut(BaseModel):
    id: str
    user_id: str
    title: str
    summary: str
    tags: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime
