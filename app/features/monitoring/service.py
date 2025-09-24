from __future__ import annotations

from typing import Any


def p95(nums: list[int]) -> int:
    if not nums:
        return 0
    nums = sorted(nums)
    k = int(round(0.95 * (len(nums) - 1)))
    return nums[k]


def summarize(requests: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(requests)
    ok = sum(1 for r in requests if r.get("status") == "ok")
    err = sum(1 for r in requests if r.get("status") == "error")
    rl = sum(1 for r in requests if r.get("status") == "rate_limited")
    lat = [int(r.get("latency_ms") or 0) for r in requests if r.get("latency_ms") is not None]
    usage_in = sum(int(r.get("usage_in") or 0) for r in requests)
    usage_out = sum(int(r.get("usage_out") or 0) for r in requests)
    return {
        "total": total,
        "ok": ok,
        "error": err,
        "rate_limited": rl,
        "avg_latency_ms": (sum(lat) / len(lat)) if lat else 0,
        "p95_latency_ms": p95(lat) if lat else 0,
        "tokens_in": usage_in,
        "tokens_out": usage_out,
    }
