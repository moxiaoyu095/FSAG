"""In-memory token-bucket rate limiter.

For production deployments behind multiple BFF instances, replace with a
Redis-backed implementation (e.g. redis + lua script) so the limit is shared.
"""

from __future__ import annotations

import time
from collections import defaultdict

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp


class _Bucket:
    __slots__ = ("tokens", "last")

    def __init__(self, capacity: float) -> None:
        self.tokens = capacity
        self.last = time.monotonic()


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """Token-bucket rate limiter keyed by client IP."""

    def __init__(
        self,
        app: ASGIApp,
        rate_per_minute: int = 60,
        burst: int = 20,
    ) -> None:
        super().__init__(app)
        self.rate = rate_per_minute / 60.0  # tokens per second
        self.burst = burst
        self._buckets: dict[str, _Bucket] = defaultdict(lambda: _Bucket(self.burst))

    def _allow(self, key: str) -> bool:
        bucket = self._buckets[key]
        now = time.monotonic()
        elapsed = now - bucket.last
        bucket.tokens = min(self.burst, bucket.tokens + elapsed * self.rate)
        bucket.last = now
        if bucket.tokens >= 1.0:
            bucket.tokens -= 1.0
            return True
        return False

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint):
        client_ip = request.client.host if request.client else "unknown"
        if not self._allow(client_ip):
            return JSONResponse(
                status_code=429,
                content={"error": "Too many requests. Please slow down."},
                headers={"Retry-After": "5"},
            )
        return await call_next(request)
