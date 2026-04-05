"""
Synapse – Analytics ARQ Tasks
Processes attempt_made and quiz_completed events.
"""
from arq import ArqRedis


async def process_attempt_made(ctx: dict, payload: dict) -> None:
    """
    Triggered by: emit_attempt_made()
    Responsibilities:
      - Update per-topic accuracy counters
      - (Future) detect weak topic thresholds and notify user
    """
    # Payload: user_id, question_id, topic_tags, is_correct, time_taken, score_awarded
    # Analytics are aggregated on-demand from the attempts table.
    # This is a hook for future incremental counters (e.g. Redis HLL or counters).
    pass  # No-op for MVP — analytics_service queries DB directly


async def process_quiz_completed(ctx: dict, payload: dict) -> None:
    """
    Triggered by: emit_quiz_completed()
    Responsibilities:
      - Enqueue leaderboard update for quiz score
      - (Future) trigger badge/achievement checks
    """
    redis: ArqRedis = ctx["redis"]
    user_id = payload["user_id"]
    total_score = payload["total_score"]
    topics = payload.get("topics", [])

    # Enqueue leaderboard update as a separate task
    await redis.enqueue_job(
        "process_leaderboard_update",
        {"user_id": user_id, "score": total_score, "topics": topics},
    )
