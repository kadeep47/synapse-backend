"""
Synapse – Leaderboard ARQ Tasks
Updates Redis Sorted Sets after quiz/speedrun completion.
"""
from datetime import UTC, datetime

from redis.asyncio import Redis

from app.core.config import settings
from app.utils.helpers import weekly_leaderboard_key, topic_leaderboard_key


async def process_leaderboard_update(ctx: dict, payload: dict) -> None:
    """
    Triggered by: emit_quiz_completed() → process_quiz_completed()
    Updates global, weekly, and topic leaderboards.
    """
    redis: Redis = ctx["redis"]
    user_id: str = payload["user_id"]
    score: float = float(payload["score"])
    topics: list[str] = payload.get("topics", [])

    # Global leaderboard
    await redis.zincrby(settings.leaderboard_global_key, score, user_id)

    # Weekly leaderboard
    now = datetime.now(UTC)
    weekly_key = weekly_leaderboard_key(now.year, now.isocalendar().week)
    await redis.zincrby(weekly_key, score, user_id)
    # Expire weekly key at end of week (7 days safety margin)
    await redis.expire(weekly_key, 60 * 60 * 24 * 8)

    # Per-topic leaderboards
    for topic in topics:
        await redis.zincrby(topic_leaderboard_key(topic), score, user_id)


async def process_speedrun_completed(ctx: dict, payload: dict) -> None:
    """
    Triggered by: emit_quiz_completed() for speedrun type.
    Same as process_leaderboard_update — speedrun scores count toward global.
    """
    await process_leaderboard_update(ctx, payload)
