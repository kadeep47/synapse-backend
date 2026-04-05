"""
Synapse – Redis Connection Pool
Single shared async Redis client for the entire application.
"""
from redis.asyncio import Redis, ConnectionPool

from app.core.config import settings

# Module-level pool (created once at startup)
_pool: ConnectionPool | None = None
_redis: Redis | None = None


async def init_redis() -> None:
    """Initialize the Redis connection pool. Called at app startup."""
    global _pool, _redis
    _pool = ConnectionPool.from_url(
        settings.redis_url,
        decode_responses=True,
        max_connections=20,
    )
    _redis = Redis(connection_pool=_pool)


async def close_redis() -> None:
    """Close the Redis connection pool. Called at app shutdown."""
    global _redis, _pool
    if _redis:
        await _redis.aclose()
        _redis = None
    if _pool:
        await _pool.aclose()
        _pool = None


def get_redis() -> Redis:
    """
    Return the shared Redis client.
    Raises RuntimeError if Redis has not been initialized.
    """
    if _redis is None:
        raise RuntimeError("Redis is not initialized. Call init_redis() first.")
    return _redis
