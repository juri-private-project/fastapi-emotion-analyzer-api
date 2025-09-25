from datetime import datetime
from typing import Any

from pydantic import BaseModel


class InsightOut(BaseModel):
    id: str
    user_id: str
    source: str
    source_id: str
    sentiment: str | None = None
    topics: dict[str, float]
    triggers: dict[str, Any] | None = None
    created_at: datetime
