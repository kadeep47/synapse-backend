"""
Synapse – Rate Limiter Middleware
Redis-backed sliding window rate limiting per user (or IP for unauthenticated).
Applied globally via FastAPI middleware.
"""
import time
import uuid

from fastapi import Request, Response
from jose import jwt
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.redis import get_redis
from app.core.config import settings
from app.utils.constants import REDIS_RATELIMIT_PREFIX


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """
    Sliding window rate limiter.
    Key: ratelimit:{user_id or IP}:{endpoint}
    Window: configurable seconds
    Limit: configurable max requests

    Unauthenticated requests are keyed by client IP.
    Authenticated requests extract user_id from the Authorization header
    (decoded lazily — no full JWT validation here, just the sub claim).
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # Skip rate limiting for health checks and docs
        if request.url.path in {"/health", "/docs", "/openapi.json", "/redoc"}:
            return await call_next(request)

        try:
            redis = get_redis()
        except RuntimeError:
            # Redis not initialized — pass through (fail open)
            return await call_next(request)

        identifier = self._get_identifier(request)
        key = f"{REDIS_RATELIMIT_PREFIX}{identifier}:{request.url.path}"

        now = time.time()
        window = settings.rate_limit_window_seconds
        limit = settings.rate_limit_requests

        # Sliding window via sorted set (unique member per request avoids same-timestamp collisions)
        pipe = redis.pipeline()
        pipe.zremrangebyscore(key, 0, now - window)
        pipe.zadd(key, {f"{now}:{uuid.uuid4().hex}": now})
        pipe.zcard(key)
        pipe.expire(key, window)
        results = await pipe.execute()

        request_count = results[2]

        if request_count > limit:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Try again later.",
                    "retry_after": window,
                },
                headers={"Retry-After": str(window)},
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, limit - request_count))
        return response

    def _get_identifier(self, request: Request) -> str:
        """Extract user identifier from Authorization header (JWT sub) or fall back to IP."""
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            try:
                token = auth[7:]
                payload = jwt.decode(
                    token,
                    settings.secret_key,
                    algorithms=[settings.algorithm],
                    options={"verify_exp": False},  # Expiry checked elsewhere
                )
                return f"user:{payload.get('sub', 'unknown')}"
            except Exception:
                pass
        return f"ip:{request.client.host if request.client else 'unknown'}"
