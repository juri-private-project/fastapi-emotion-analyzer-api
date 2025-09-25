from __future__ import annotations

from typing import Any, Protocol


class InferenceProvider(Protocol):
    async def run(self, *, input_meta: dict[str, Any]) -> dict[str, Any]: ...
