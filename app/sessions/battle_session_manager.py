"""
Synapse – Battle Session Manager
Manages live battle state using Redis Pub/Sub.

Architecture:
  - Each battle has a dedicated Redis channel: battle:{session_id}
  - Both players subscribe to this channel via WebSocket handler
  - State changes (answers, score updates, game end) are published here
  - BattleSessionManager is the single source of truth during live play
  - On completion, final state is persisted to PostgreSQL by ARQ worker
"""
import json
import uuid

from redis.asyncio import Redis

from app.schemas.battle import WSMessage
from app.utils.constants import REDIS_BATTLE_PREFIX

BATTLE_STATE_TTL = 60 * 60  # 1 hour


class BattleSessionManager:

    def __init__(self, redis: Redis):
        self.redis = redis

    def _channel(self, battle_id: uuid.UUID) -> str:
        return f"{REDIS_BATTLE_PREFIX}channel:{battle_id}"

    def _state_key(self, battle_id: uuid.UUID) -> str:
        return f"{REDIS_BATTLE_PREFIX}state:{battle_id}"

    async def set_state(self, battle_id: uuid.UUID, state: dict) -> None:
        """Persist battle state dict to Redis for fast reads between events."""
        await self.redis.setex(
            self._state_key(battle_id),
            BATTLE_STATE_TTL,
            json.dumps(state, default=str),
        )

    async def get_state(self, battle_id: uuid.UUID) -> dict | None:
        raw = await self.redis.get(self._state_key(battle_id))
        return json.loads(raw) if raw else None

    async def publish(self, battle_id: uuid.UUID, event: str, data: dict) -> None:
        """
        Broadcast an event to all subscribers on this battle's channel.
        WebSocket handlers subscribe and forward messages to clients.
        """
        message = WSMessage(event=event, data=data)
        await self.redis.publish(
            self._channel(battle_id),
            message.model_dump_json(),
        )

    async def subscribe(self, battle_id: uuid.UUID):
        """
        Return a Redis PubSub subscription to this battle's channel.
        Used by WebSocket handler to receive and forward events.
        """
        pubsub = self.redis.pubsub()
        await pubsub.subscribe(self._channel(battle_id))
        return pubsub

    async def cleanup(self, battle_id: uuid.UUID) -> None:
        """Remove battle state from Redis after persistence to DB."""
        await self.redis.delete(self._state_key(battle_id))
