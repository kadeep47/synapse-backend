"""
Synapse – Event Handlers
Maps event types to processing functions.
Called by ARQ workers after pulling from the event queue.
"""
from app.events.event_types import EventType


EVENT_HANDLER_REGISTRY: dict[str, str] = {
    # event_type → ARQ task function name (resolved at worker startup)
    EventType.ATTEMPT_MADE: "process_attempt_made",
    EventType.QUIZ_COMPLETED: "process_quiz_completed",
    EventType.BATTLE_FINISHED: "process_battle_finished",
    EventType.SPEEDRUN_COMPLETED: "process_speedrun_completed",
    EventType.LEADERBOARD_UPDATE: "process_leaderboard_update",
    EventType.ELO_UPDATE: "process_elo_update",
}


def get_handler_name(event_type: str) -> str | None:
    """Return the ARQ task name for a given event type string."""
    return EVENT_HANDLER_REGISTRY.get(event_type)
