from __future__ import annotations

from enum import StrEnum
import uuid

from tortoise import fields, models


class UserRole(StrEnum):
    admin = "admin"
    manager = "manager"
    user = "user"


class User(models.Model):
    """
    users 테이블과 매칭
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    id_bin_hex = fields.CharField(max_length=32, unique=True)
    username = fields.CharField(max_length=50, unique=True)
    email = fields.CharField(max_length=255, unique=True)
    phone_number = fields.CharField(max_length=20)
    password_hash = fields.CharField(max_length=255)
    role: UserRole = fields.CharEnumField(UserRole, default=UserRole.user)
    is_active = fields.BooleanField(default=True)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "users"
        indexes = (("created_at",),)
