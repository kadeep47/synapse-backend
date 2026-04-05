"""
Synapse – Event Publisher
Publishes domain events to Redis for ARQ workers to consume.

Events are published as JSON to a Redis LIST (LPUSH).
ARQ workers BRPOP from the list and dispatch to handlers.

This keeps API response time small — heavy work happens async.
"""
import json
import uuid
from datetime import UTC, datetime

from redis.asyncio import Redis

from app.events.event_types import EventType

EVENT_QUEUE_KEY = "synapse:events"


async def publish_event(
    redis: Redis,
    event_type: EventType,
    payload: dict,
) -> None:
    """
    Push an event onto the Redis event queue.
    Workers consume from this list asynchronously.
    """
    event = {
        "event_type": event_type.value,
        "payload": payload,
        "published_at": datetime.now(UTC).isoformat(),
        "event_id": str(uuid.uuid4()),
    }
    await redis.lpush(EVENT_QUEUE_KEY, json.dumps(event, default=str))


# ── Typed helper publishers ───────────────────────────────────────────────────

async def emit_attempt_made(
    redis: Redis,
    user_id: str,
    question_id: str,
    topic_tags: list[str],
    is_correct: bool,
    time_taken: float,
    score_awarded: float,
) -> None:
    await publish_event(redis, EventType.ATTEMPT_MADE, {
        "user_id": user_id,
        "question_id": question_id,
        "topic_tags": topic_tags,
        "is_correct": is_correct,
        "time_taken": time_taken,
        "score_awarded": score_awarded,
    })


async def emit_quiz_completed(
    redis: Redis,
    user_id: str,
    session_id: str,
    session_type: str,
    total_score: float,
    topics: list[str],
) -> None:
    await publish_event(redis, EventType.QUIZ_COMPLETED, {
        "user_id": user_id,
        "session_id": session_id,
        "session_type": session_type,
        "total_score": total_score,
        "topics": topics,
    })


async def emit_battle_finished(
    redis: Redis,
    battle_session_id: str,
    winner_id: str,
    loser_id: str,
    player1_score: float,
    player2_score: float,
) -> None:
    await publish_event(redis, EventType.BATTLE_FINISHED, {
        "battle_session_id": battle_session_id,
        "winner_id": winner_id,
        "loser_id": loser_id,
        "player1_score": player1_score,
        "player2_score": player2_score,
    })
