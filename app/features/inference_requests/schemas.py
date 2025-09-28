from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class InferenceIn(BaseModel):
    model_name: str
    model_version: str
    prompt: str
    options: dict[str, Any] | None = None


class InferenceOut(BaseModel):
    request_id: str
    output: dict[str, Any]
    score: dict[str, Any]
    meta: dict[str, Any]
    latency_ms: int | None
    created_at: datetime


class RequestOut(BaseModel):
    id: str
    user_id: str
    model_name: str
    model_version: str
    status: str
    latency_ms: int | None
    created_at: datetime
