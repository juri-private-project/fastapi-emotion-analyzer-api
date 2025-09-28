from __future__ import annotations

from . import repository as repo
from .models import SafetyRule


async def create_rule(*, key: str, pattern: str, action: str) -> SafetyRule:
    return await repo.create(key=key, pattern=pattern, action=action)


async def list_rules(*, q: str | None = None) -> list[SafetyRule]:
    return await repo.list_rules(q=q)
