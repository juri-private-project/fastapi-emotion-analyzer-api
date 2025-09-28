from datetime import datetime

from pydantic import BaseModel


class SafetyRuleIn(BaseModel):
    key: str  # 예: "self_harm", "violence"
    pattern: str  # 정규식/키워드 등
    action: str  # 예: "block" | "warn" | "review"


class SafetyRuleOut(BaseModel):
    id: str
    key: str
    pattern: str
    action: str
    created_at: datetime
