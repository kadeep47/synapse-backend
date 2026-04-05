"""
Synapse – Leaderboard Service
All reads/writes go through Redis Sorted Sets.
Leaderboard is NEVER computed on request — only read.
Updates are triggered asynchronously by ARQ workers post-event.
"""
from datetime import datetime, UTC

from redis.asyncio import Redis

from app.core.config import settings
from app.utils.helpers import weekly_leaderboard_key, topic_leaderboard_key


class LeaderboardService:

    def __init__(self, redis: Redis):
        self.redis = redis

    # ── Write (called by ARQ workers only) ────────────────────────────────────

    async def add_score(
        self,
        user_id: str,
        score: float,
        leaderboard_key: str,
    ) -> None:
        """
        Increment a user's score in the given sorted set.
        Uses ZINCRBY so multiple sessions accumulate.
        """
        await self.redis.zincrby(leaderboard_key, score, user_id)

    async def update_global(self, user_id: str, score: float) -> None:
        await self.add_score(user_id, score, settings.leaderboard_global_key)

    async def update_weekly(self, user_id: str, score: float) -> None:
        now = datetime.now(UTC)
        key = weekly_leaderboard_key(now.year, now.isocalendar().week)
        await self.add_score(user_id, score, key)

    async def update_topic(self, user_id: str, topic: str, score: float) -> None:
        key = topic_leaderboard_key(topic)
        await self.add_score(user_id, score, key)

    # ── Read ──────────────────────────────────────────────────────────────────

    async def get_top(
        self,
        leaderboard_key: str,
        top_n: int = 100,
    ) -> list[dict]:
        """
        Returns top N entries: [{"user_id": ..., "score": ...}, ...]
        Results are in descending order (highest first).
        """
        entries = await self.redis.zrevrange(
            leaderboard_key, 0, top_n - 1, withscores=True
        )
        return [{"user_id": uid, "score": score} for uid, score in entries]

    async def get_user_rank(self, leaderboard_key: str, user_id: str) -> int | None:
        """Return 1-indexed rank (1 = top), or None if not on board."""
        rank = await self.redis.zrevrank(leaderboard_key, user_id)
        return (rank + 1) if rank is not None else None

    async def get_user_score(self, leaderboard_key: str, user_id: str) -> float | None:
        score = await self.redis.zscore(leaderboard_key, user_id)
        return float(score) if score is not None else None

    async def get_global_top(self, top_n: int = 100) -> list[dict]:
        return await self.get_top(settings.leaderboard_global_key, top_n)

    async def get_weekly_top(self, top_n: int = 100) -> list[dict]:
        now = datetime.now(UTC)
        key = weekly_leaderboard_key(now.year, now.isocalendar().week)
        return await self.get_top(key, top_n)

    async def get_topic_top(self, topic: str, top_n: int = 100) -> list[dict]:
        key = topic_leaderboard_key(topic)
        return await self.get_top(key, top_n)
