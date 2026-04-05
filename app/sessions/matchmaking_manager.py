"""
Synapse – Matchmaking Manager (Placeholder)
Redis-based queue state manager for matchmaking.
Complements MatchmakingService (business logic) with Redis operations.
"""
import json
import uuid
from datetime import UTC, datetime

from redis.asyncio import Redis

from app.utils.constants import REDIS_QUEUE_PREFIX

QUEUE_KEY = f"{REDIS_QUEUE_PREFIX}global"


class MatchmakingManager:
    """
    Manages the Redis matchmaking queue state.
    Uses a Redis Hash to store per-user queue entries keyed by user_id.

    Future: Use Redis Sorted Set keyed by ELO for efficient range queries.
    """

    def __init__(self, redis: Redis):
        self.redis = redis

    async def enqueue(self, user_id: str, elo: int) -> None:
        """Add user to the queue."""
        entry = {
            "user_id": user_id,
            "elo": elo,
            "joined_at": datetime.now(UTC).isoformat(),
        }
        await self.redis.hset(QUEUE_KEY, user_id, json.dumps(entry))

    async def dequeue(self, user_id: str) -> None:
        """Remove user from the queue."""
        await self.redis.hdel(QUEUE_KEY, user_id)

    async def get_all(self) -> list[dict]:
        """Return all current queue entries."""
        raw = await self.redis.hgetall(QUEUE_KEY)
        return [json.loads(v) for v in raw.values()]

    async def find_opponent(self, user_id: str, elo: int, elo_range: int) -> dict | None:
        """
        Find an opponent within ELO range.
        Returns opponent entry dict or None.
        TODO: Implement ELO-sorted search using Redis ZRANGEBYSCORE.
        """
        all_entries = await self.get_all()
        for entry in all_entries:
            if entry["user_id"] == user_id:
                continue
            if abs(entry["elo"] - elo) <= elo_range:
                return entry
        return None

    async def queue_size(self) -> int:
        return await self.redis.hlen(QUEUE_KEY)
