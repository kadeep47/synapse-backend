"""
Synapse – Quiz Session Manager
Bridges Redis (fast active state) and PostgreSQL (persistent source of truth).

Active session state is written to Redis for fast reads during a quiz.
On session completion or abandonment, state is synced to PostgreSQL.
"""
import json
import uuid

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.quiz_session import QuizSession
from app.utils.constants import REDIS_SESSION_PREFIX
from app.utils.enums import SessionStatus


SESSION_TTL_SECONDS = 60 * 60 * 2  # 2 hours


class QuizSessionManager:

    def __init__(self, redis: Redis):
        self.redis = redis

    def _key(self, session_id: uuid.UUID) -> str:
        return f"{REDIS_SESSION_PREFIX}{session_id}"

    async def cache_session(self, session: QuizSession) -> None:
        """
        Write active session state to Redis.
        Called after session creation and after each answer.
        """
        data = {
            "id": str(session.id),
            "user_id": str(session.user_id),
            "session_type": session.session_type.value,
            "status": session.status.value,
            "question_ids": session.question_ids,
            "current_index": session.current_index,
            "score": session.score,
            "config": session.config,
            "time_limit_seconds": session.time_limit_seconds,
        }
        await self.redis.setex(
            self._key(session.id),
            SESSION_TTL_SECONDS,
            json.dumps(data),
        )

    async def get_cached_session(self, session_id: uuid.UUID) -> dict | None:
        """
        Read session state from Redis.
        Returns None if session has expired or does not exist.
        """
        raw = await self.redis.get(self._key(session_id))
        if raw:
            return json.loads(raw)
        return None

    async def invalidate(self, session_id: uuid.UUID) -> None:
        """Remove session from Redis cache (on completion or abandonment)."""
        await self.redis.delete(self._key(session_id))

    async def extend_ttl(self, session_id: uuid.UUID) -> None:
        """Extend session TTL to prevent expiry during active play."""
        await self.redis.expire(self._key(session_id), SESSION_TTL_SECONDS)
