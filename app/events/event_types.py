"""
Synapse – Event Types
Defines all domain events emitted by the system.
Events drive the async processing pipeline (ARQ workers).
"""
from enum import Enum


class EventType(str, Enum):
    ATTEMPT_MADE = "attempt_made"
    QUIZ_COMPLETED = "quiz_completed"
    SPEEDRUN_COMPLETED = "speedrun_completed"
    BATTLE_FINISHED = "battle_finished"
    LEADERBOARD_UPDATE = "leaderboard_update"
    ELO_UPDATE = "elo_update"
