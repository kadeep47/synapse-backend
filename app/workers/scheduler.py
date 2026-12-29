"""
Synapse – ARQ Scheduled Jobs (Cron)
Periodic maintenance tasks run by the ARQ worker on schedule.
"""
from datetime import UTC, datetime, timedelta

from redis.asyncio import Redis

from app.utils.helpers import weekly_leaderboard_key


async def reset_weekly_leaderboard(ctx: dict) -> None:
    """
    Runs every Monday at 00:00 UTC.
    Archives the previous week's leaderboard and clears it to start fresh.

    Note: The weekly key already has a TTL set on write (8 days).
    This job provides an explicit archive hook for future storage needs.
    """
    redis: Redis = ctx["redis"]
    now = datetime.now(UTC)

    # Previous ISO week (handles 53-week years correctly)
    prev_iso = (now - timedelta(days=7)).isocalendar()
    prev_year, prev_week = prev_iso.year, prev_iso.week

    prev_key = weekly_leaderboard_key(prev_year, prev_week)

    # Archive: copy to persistent set (future: write to DB / S3)
    archive_key = f"leaderboard:archive:{prev_year}:w{prev_week:02d}"
    top_entries = await redis.zrevrange(prev_key, 0, -1, withscores=True)
    if top_entries:
        pipeline = redis.pipeline()
        pipeline.delete(archive_key)
        for user_id, score in top_entries:
            pipeline.zadd(archive_key, {user_id: score})
        await pipeline.execute()

    # The live weekly key expires naturally via TTL
