from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class InferenceIn(BaseModel):
    user_id: str
    model_name: str
    model_version: str
    input_meta: dict[str, Any] = Field(default_factory=dict)


class InferenceOut(BaseModel):
    request_id: str
    status: str
    output: dict[str, Any]
    latency_ms: int | None = None
    error_code: str | None = None


class FeedbackIn(BaseModel):
    request_id: str | None = None
    prediction_id: str | None = None
    user_id: str
    rating: int | None = None
    label: str | None = None
    comment: str | None = None


class FeedbackOut(BaseModel):
    id: str
    created_at: datetime
