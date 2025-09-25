from __future__ import annotations

import uuid

from tortoise import fields, models


class AuditLogRecord(models.Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    actor_id = fields.CharField(max_length=36, null=True, index=True)
    action = fields.CharField(max_length=50)
    resource = fields.CharField(max_length=200, null=True)
    ip = fields.CharField(max_length=45, null=True)
    ua = fields.TextField(null=True)
    result = fields.CharField(max_length=30)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "audit_logs"
        indexes = (("action", "created_at"), ("resource", "created_at"))
