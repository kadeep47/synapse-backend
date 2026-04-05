"""
Synapse – Anti-Cheat Middleware / Helpers
Prevents duplicate answer submissions and validates timing plausibility.

Applied at the service layer (not HTTP middleware) to have access
to session state and question context.
"""
from redis.asyncio import Redis

from app.utils.constants import (
    REDIS_DEDUP_PREFIX,
    MIN_ANSWER_TIME_SECONDS,
    MAX_ANSWER_TIME_SECONDS,
)

DEDUP_TTL_SECONDS = 60 * 30  # 30 minutes


async def check_duplicate_attempt(
    redis: Redis,
    session_id: str,
    question_id: str,
) -> bool:
    """
    Returns True if this (session, question) pair has already been answered.
    Uses Redis SET with TTL as dedup store.
    """
    key = f"{REDIS_DEDUP_PREFIX}{session_id}:{question_id}"
    result = await redis.exists(key)
    return result > 0


async def mark_attempt_submitted(
    redis: Redis,
    session_id: str,
    question_id: str,
) -> None:
    """Mark a (session, question) pair as submitted to prevent duplicates."""
    key = f"{REDIS_DEDUP_PREFIX}{session_id}:{question_id}"
    await redis.setex(key, DEDUP_TTL_SECONDS, "1")


def validate_time_taken(time_taken: float) -> tuple[bool, str | None]:
    """
    Validate that time_taken is within plausible bounds.
    Returns (is_valid, error_message).
    """
    if time_taken < MIN_ANSWER_TIME_SECONDS:
        return False, f"Answer time too fast ({time_taken}s). Minimum is {MIN_ANSWER_TIME_SECONDS}s."
    if time_taken > MAX_ANSWER_TIME_SECONDS:
        return False, f"Answer time exceeds maximum ({MAX_ANSWER_TIME_SECONDS}s)."
    return True, None
