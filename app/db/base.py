"""
Synapse – Alembic Model Collector
Import ALL models here so Alembic can auto-detect them for migrations.
"""
# flake8: noqa
from app.core.database import Base  # noqa: F401 — Base must be imported first

from app.models.user import User, DeviceSession  # noqa: F401
from app.models.question import Question  # noqa: F401
from app.models.attempt import Attempt  # noqa: F401
from app.models.quiz_session import QuizSession  # noqa: F401
from app.models.battle_session import BattleSession  # noqa: F401
from app.models.matchmaking_queue import MatchmakingQueue  # noqa: F401
from app.models.match import Match  # noqa: F401

__all__ = [
    "Base",
    "User",
    "DeviceSession",
    "Question",
    "Attempt",
    "QuizSession",
    "BattleSession",
    "MatchmakingQueue",
    "Match",
]
