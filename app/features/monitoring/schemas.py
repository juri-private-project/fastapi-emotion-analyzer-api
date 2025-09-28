from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class TimeseriesOut(BaseModel):
    ts: datetime
    cnt: int
    ok_cnt: int
    avg_latency: float | None


class RequestRowOut(BaseModel):
    id: str
    user_id: str
    model_name: str
    model_version: str
    latency_ms: int | None
    status: str
    created_at: datetime


class AuditOut(BaseModel):
    id: str
    actor_id: str | None
    action: str
    resource: str | None
    ip: str | None
    ua: str | None
    result: str
    created_at: datetime
