"""
Synapse – QuizSession Model
Represents a stateful practice or speedrun quiz session.
A session is NOT a request — it is a persistent game state.
"""
import uuid

from sqlalchemy import Enum as SAEnum, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.utils.enums import SessionStatus, SessionType


class QuizSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    A quiz session tracks state for a single user's practice or speedrun game.

    Lifecycle: active → completed | abandoned

    `question_ids` is an ordered JSONB array of question UUIDs pre-selected
    by the Quiz Engine at session start.

    `config` is a JSONB blob storing session configuration (topic filters,
    difficulty bounds, time limit for speedrun, etc.).
    """
    __tablename__ = "quiz_sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_type: Mapped[SessionType] = mapped_column(
        SAEnum(SessionType, name="session_type_enum"), nullable=False
    )
    status: Mapped[SessionStatus] = mapped_column(
        SAEnum(SessionStatus, name="session_status_enum"),
        default=SessionStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    # Pre-selected question list for this session
    question_ids: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)

    # Which question the user is currently on (0-indexed)
    current_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Running score
    score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Session configuration (difficulty, topics, count, time limit, etc.)
    config: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    # Speedrun: time limit in seconds (null for practice)
    time_limit_seconds: Mapped[int | None] = mapped_column(Integer)

    # ── Relationships ─────────────────────────────────────────────────────────
    user: Mapped["User"] = relationship("User", back_populates="quiz_sessions")  # type: ignore[name-defined]

    def __repr__(self) -> str:
        return f"<QuizSession id={self.id} type={self.session_type} status={self.status}>"
