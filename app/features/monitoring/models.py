# app/features/monitoring/models.py
from __future__ import annotations

from enum import Enum
import uuid

from tortoise import fields, models


class AuditResult(str, Enum):
    success = "success"
    deny = "deny"
    revoke = "revoke"
    reuse_detected = "reuse_detected"


class AuditLogRecord(models.Model):
    """
    감사 로그 (audit_logs)
    - ERD 컬럼에 맞춰 단순 매핑.
    - 모니터링 API에서 최근 이벤트, 액션별 집계 등에 사용.
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)

    # 누가/무엇을
    actor_id = fields.CharField(max_length=36, null=True, index=True)  # users.id (nullable)
    action = fields.CharField(max_length=50)  # e.g. 'login', 'refresh', ...
    resource = fields.CharField(max_length=200, null=True)  # e.g. 'family:{uuid}', 'model:{name}'

    # 접속 정보
    ip = fields.CharField(max_length=45, null=True)  # IPv4/IPv6
    ua = fields.TextField(null=True)

    # 결과
    result = fields.CharField(max_length=30, null=False)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "audit_logs"
        indexes = (
            ("action", "created_at"),
            ("resource", "created_at"),
        )
