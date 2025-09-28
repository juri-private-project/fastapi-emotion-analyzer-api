from __future__ import annotations

from tortoise.expressions import Q
from tortoise.queryset import QuerySet

from .models import SafetyRule


async def create(*, key: str, pattern: str, action: str) -> SafetyRule:
    return await SafetyRule.create(key=key, pattern=pattern, action=action)


async def list_rules(*, q: str | None = None) -> list[SafetyRule]:
    qs: QuerySet[SafetyRule] = SafetyRule.all().order_by("-created_at")
    if q:
        qs = qs.filter(Q(key__icontains=q) | Q(pattern__icontains=q) | Q(action__icontains=q))
    rows = await qs
    return list(rows)
