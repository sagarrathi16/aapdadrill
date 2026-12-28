"""In-memory per-IP token bucket rate limiter for expensive endpoints.

Vercel Functions keep state per instance, so this is a best-effort guard against
accidental credit burn and abuse on the public demo. It is intentionally small
and dependency-free.
"""
from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass
from typing import Callable

from fastapi import HTTPException, Request


@dataclass
class _Bucket:
    tokens: float
    updated_at: float
    capacity: float
    refill_per_second: float


class RateLimiter:
    def __init__(self, clock: Callable[[], float] | None = None):
        self._clock = clock or time.monotonic
        self._buckets: dict[tuple[str, str], _Bucket] = {}
        self._lock = threading.Lock()

    def check(self, key: str, scope: str, *, capacity: int, window_seconds: float) -> tuple[bool, float]:
        """Consume one token for (scope, key). Returns (allowed, retry_after_seconds)."""
        capacity = max(1, int(capacity))
        window_seconds = max(1.0, float(window_seconds))
        refill = capacity / window_seconds
        now = self._clock()
        with self._lock:
            bucket = self._buckets.get((scope, key))
            if bucket is None:
                bucket = _Bucket(
                    tokens=float(capacity),
                    updated_at=now,
                    capacity=float(capacity),
                    refill_per_second=refill,
                )
                self._buckets[(scope, key)] = bucket
            else:
                elapsed = max(0.0, now - bucket.updated_at)
                bucket.tokens = min(float(capacity), bucket.tokens + elapsed * refill)
                bucket.updated_at = now
                bucket.capacity = float(capacity)
                bucket.refill_per_second = refill
            if bucket.tokens >= 1.0:
                bucket.tokens -= 1.0
                return True, 0.0
            deficit = 1.0 - bucket.tokens
            retry_after = deficit / bucket.refill_per_second if bucket.refill_per_second > 0 else window_seconds
            return False, max(0.1, retry_after)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    real_ip = request.headers.get("x-real-ip")
    if real_ip and real_ip.strip():
        return real_ip.strip()
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(
    limiter: RateLimiter,
    request: Request,
    scope: str,
    *,
    capacity: int,
    window_seconds: float,
) -> None:
    allowed, retry_after = limiter.check(
        client_ip(request), scope, capacity=capacity, window_seconds=window_seconds
    )
    if allowed:
        return
    retry_seconds = max(1, int(math.ceil(retry_after)))
    raise HTTPException(
        status_code=429,
        detail=(
            f"Rate limit exceeded for {scope}: max {max(1, int(capacity))} requests per "
            f"{int(window_seconds)}s. Retry in {retry_seconds}s."
        ),
        headers={"Retry-After": str(retry_seconds)},
    )
