from __future__ import annotations

from enum import Enum
from typing import Any
import uuid

from tortoise import fields, models


class RequestStatus(str, Enum):
    PENDING = "PENDING"
    OK = "OK"
    ERR = "ERR"


class RequestRecord(models.Model):
    """
    추론 요청 단위 로그
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    user_id = fields.CharField(max_length=36, index=True)

    model_name = fields.CharField(max_length=100, null=False)
    model_version = fields.CharField(max_length=50, null=False)

    status: RequestStatus = fields.CharEnumField(
        RequestStatus, default=RequestStatus.PENDING, null=False
    )
    latency_ms = fields.IntField(null=True)
    error_code = fields.CharField(max_length=50, null=True)

    input_meta: dict[str, Any] = fields.JSONField(null=False, default=dict)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "inference_requests"
        indexes = (("user_id", "created_at"), ("model_name", "created_at"))


class PredictionRecord(models.Model):
    """
    추론 결과 (요청:결과 = 1:N 가능)
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)

    # ✅ 타입 주석 추가
    request: fields.ForeignKeyRelation[RequestRecord] = fields.ForeignKeyField(
        "models.RequestRecord",
        related_name="predictions",
        on_delete=fields.CASCADE,
    )

    output: dict[str, Any] = fields.JSONField(null=False, default=dict)
    score: dict[str, Any] = fields.JSONField(null=False, default=dict)
    meta: dict[str, Any] = fields.JSONField(null=False, default=dict)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "predictions"
        indexes = (("request_id",),)


class FeedbackRecord(models.Model):
    """
    피드백 (요청 또는 예측에 연결; 둘 중 하나만 채워도 됨)
    """

    id = fields.UUIDField(pk=True, default=uuid.uuid4)

    # ✅ 타입 주석 추가 (nullable FK)
    request: fields.ForeignKeyNullableRelation[RequestRecord] = fields.ForeignKeyField(
        "models.RequestRecord",
        related_name="feedbacks",
        on_delete=fields.SET_NULL,
        null=True,
    )
    prediction: fields.ForeignKeyNullableRelation[PredictionRecord] = fields.ForeignKeyField(
        "models.PredictionRecord",
        related_name="feedbacks",
        on_delete=fields.SET_NULL,
        null=True,
    )

    rating = fields.IntField(null=True)
    label = fields.CharField(max_length=50, null=True)
    comment = fields.TextField(null=True)

    user_id = fields.CharField(max_length=36, index=True)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "feedback"
        indexes = (("request_id",), ("prediction_id",), ("user_id", "created_at"))
