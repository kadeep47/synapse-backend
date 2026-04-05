"""
Synapse – Speed Run Service
Manages time-constrained quiz sessions.
Inherits question selection from Quiz Engine but adds:
  - Session timer enforcement
  - Rapid question validation
  - Final score normalization
"""
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.quiz_session import QuizSession
from app.schemas.quiz import QuizSessionCreate, SessionResult
from app.services.quiz_engine import QuizEngine
from app.utils.constants import SPEEDRUN_SESSION_DURATION_SECONDS
from app.utils.enums import SessionStatus, SessionType


class SpeedRunService:

    @staticmethod
    async def start(
        db: AsyncSession,
        user_id: uuid.UUID,
        question_count: int = 20,
        time_limit: int | None = None,
        topics: list[str] | None = None,
    ) -> QuizSession:
        """
        Start a speedrun session with a time limit.
        Delegates question selection to QuizEngine.
        """
        data = QuizSessionCreate(
            session_type=SessionType.SPEEDRUN,
            topics=topics,
            difficulty=None,  # Speedrun uses mixed difficulty
            question_count=question_count,
            time_limit_seconds=time_limit or SPEEDRUN_SESSION_DURATION_SECONDS,
        )
        return await QuizEngine.start_session(db, user_id, data)

    @staticmethod
    def is_session_expired(session: QuizSession) -> bool:
        """
        Check if the speedrun session has exceeded its time limit.
        Uses session.created_at vs. now.
        """
        if not session.time_limit_seconds:
            return False
        elapsed = (datetime.now(UTC) - session.created_at.replace(tzinfo=UTC)).total_seconds()
        return elapsed > session.time_limit_seconds

    @staticmethod
    def compute_final_result(session: QuizSession, attempts_count: int, correct_count: int) -> SessionResult:
        """
        Compute final speedrun result.
        time_taken = min(actual elapsed, time_limit).
        """
        elapsed = (datetime.now(UTC) - session.created_at.replace(tzinfo=UTC)).total_seconds()
        time_taken = min(elapsed, session.time_limit_seconds or elapsed)

        accuracy = correct_count / attempts_count if attempts_count else 0.0

        return SessionResult(
            session_id=session.id,
            session_type=session.session_type,
            total_score=session.score,
            total_questions=len(session.question_ids),
            correct_count=correct_count,
            accuracy=round(accuracy, 4),
            time_taken_seconds=round(time_taken, 2),
            rank_change=None,  # Populated after leaderboard update
        )
