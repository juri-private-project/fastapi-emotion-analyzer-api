from __future__ import annotations

import uuid

from tortoise import fields, models


# 인증 세션(액세스 토큰 jti 추적)
class AccessSession(models.Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    jti = fields.CharField(max_length=36, unique=True)
    ip_address = fields.CharField(max_length=45, null=True)
    user_agent = fields.CharField(max_length=255, null=True)
    expires_at = fields.DatetimeField()
    revoked_at = fields.DatetimeField(null=True)
    is_active = fields.BooleanField(default=True)

    user_id = fields.CharField(max_length=36)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "session"


class RefreshToken(models.Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    family_id = fields.CharField(max_length=36, index=True)
    jti = fields.CharField(max_length=36, unique=True)
    token_hash = fields.CharField(max_length=64, unique=True)
    is_active = fields.BooleanField(default=True)
    expires_at = fields.DatetimeField()
    revoked_at = fields.DatetimeField(null=True)
    last_used_at = fields.DatetimeField(null=True)

    ip_address = fields.CharField(max_length=45, null=True)
    user_agent = fields.CharField(max_length=255, null=True)

    user_id = fields.CharField(max_length=36)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "refresh_tokens"
        indexes = (("family_id",), ("user_id", "is_active"), ("family_id", "is_active"))


class ApiKey(models.Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    key_hash = fields.CharField(max_length=64, unique=True)
    scopes: list[str] = fields.JSONField(null=False, default=list)
    expires_at = fields.DatetimeField(null=True)
    is_revoked = fields.BooleanField(default=False)
    last_used_at = fields.DatetimeField(null=True)

    user_id = fields.CharField(max_length=36)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "api_keys"
        indexes = (("user_id", "is_revoked"),)
