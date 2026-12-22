import logging
import math
import time
from dataclasses import dataclass
from typing import Any, Protocol

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = logging.getLogger(__name__)

# Atomic fixed-window counter with TTL set only when the key is created.
RATE_LIMIT_LUA_SCRIPT = """
local current = redis.call("INCR", KEYS[1])
if current == 1 then
    redis.call("EXPIRE", KEYS[1], tonumber(ARGV[1]))
end
local ttl = redis.call("TTL", KEYS[1])
return {current, ttl}
"""


@dataclass(frozen=True, slots=True)
class RateLimitDecision:
    """Result of evaluating a rate-limit check for one client key."""

    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int


class RateLimiter(Protocol):
    """Contract for rate-limiting backends (Redis in prod, in-memory in unit tests)."""

    async def check(self, key: str) -> RateLimitDecision:
        """Consume one request unit for key and return the decision."""
        ...


class RedisRateLimiter:
    """Atomic Redis Lua-backed rate limiter."""

    def __init__(self, redis: Any, *, limit: int, window_seconds: int) -> None:
        self._redis = redis
        self._limit = limit
        self._window_seconds = window_seconds

    async def check(self, key: str) -> RateLimitDecision:
        redis_key = f"ratelimit:{key}"
        result = await self._redis.eval(
            RATE_LIMIT_LUA_SCRIPT,
            1,
            redis_key,
            self._window_seconds,
        )
        current = int(result[0])
        ttl = max(int(result[1]), 1)
        allowed = current <= self._limit
        remaining = max(self._limit - current, 0)
        return RateLimitDecision(
            allowed=allowed,
            limit=self._limit,
            remaining=remaining,
            retry_after_seconds=0 if allowed else ttl,
        )


class InMemoryRateLimiter:
    """Lightweight in-memory rate limiter for fast zero-Redis unit tests."""

    def __init__(self, *, limit: int, window_seconds: int) -> None:
        self._limit = limit
        self._window_seconds = window_seconds
        self._buckets: dict[str, tuple[int, float]] = {}

    async def check(self, key: str) -> RateLimitDecision:
        now = time.monotonic()
        count, reset_at = self._buckets.get(key, (0, now + self._window_seconds))
        if now >= reset_at:
            count = 0
            reset_at = now + self._window_seconds

        count += 1
        self._buckets[key] = (count, reset_at)
        allowed = count <= self._limit
        remaining = max(self._limit - count, 0)
        retry_after = 0 if allowed else max(math.ceil(reset_at - now), 1)
        return RateLimitDecision(
            allowed=allowed,
            limit=self._limit,
            remaining=remaining,
            retry_after_seconds=retry_after,
        )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Applies Redis rate limiting to non-health API endpoints with fail-open safety."""

    EXEMPT_PATHS = frozenset({"/healthz", "/readyz", "/docs", "/openapi.json", "/redoc"})

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        if request.url.path in self.EXEMPT_PATHS:
            return await call_next(request)

        limiter: RateLimiter | None = getattr(request.app.state, "rate_limiter", None)
        if limiter is None:
            return await call_next(request)

        # Local dev/k6 convenience: X-Client-ID lets load tests simulate distinct users.
        # Production note: never trust raw client headers for rate limiting; key by an
        # authenticated user_id / api_key or trusted proxy IP instead.
        client_id = request.headers.get("X-Client-ID") or (
            request.client.host if request.client else "unknown"
        )
        bucket_key = f"{client_id}:{request.url.path}"

        try:
            decision = await limiter.check(bucket_key)
        except Exception as exc:
            # Fail open: keep serving traffic if Redis limiter briefly glitches.
            logger.warning("rate_limiter_unavailable_fail_open: %s", exc)
            return await call_next(request)

        headers = {
            "X-RateLimit-Limit": str(decision.limit),
            "X-RateLimit-Remaining": str(decision.remaining),
        }

        if not decision.allowed:
            headers["Retry-After"] = str(decision.retry_after_seconds)
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Retry later.",
                    "retry_after_seconds": decision.retry_after_seconds,
                },
                headers=headers,
            )

        response = await call_next(request)
        for header_name, header_val in headers.items():
            response.headers[header_name] = header_val
        return response
