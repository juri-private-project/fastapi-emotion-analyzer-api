from __future__ import annotations

import uuid

from tortoise import fields, models

from app.features.users.models import User


class Journal(models.Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)

    user: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="journals", on_delete=fields.CASCADE
    )

    title = fields.CharField(max_length=200, null=False)
    content = fields.TextField(null=False)
    mood = fields.CharField(max_length=30, null=True)
    is_private = fields.BooleanField(null=False, default=True)
    tags: list[str] = fields.JSONField(null=False, default=list)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "journals"
        indexes = (("user_id", "created_at"),)
