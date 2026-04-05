"""
Synapse – Attempt Model
Records each answer a user gives to a question,
within the context of a quiz or battle session.
"""
import uuid

from sqlalchemy import Boolean, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Attempt(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Records a single answer attempt by a user.

    `selected_answers` mirrors the multi-answer format in Question:
        ["A"] or ["A", "C"]

    `time_taken` is in seconds (float, for sub-second precision).
    `score_awarded` is computed by the Quiz Engine at answer time.
    """
    __tablename__ = "attempts"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    quiz_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("quiz_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    battle_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("battle_sessions.id", ondelete="SET NULL"), nullable=True
    )

    selected_answers: Mapped[list] = mapped_column(JSONB, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    time_taken: Mapped[float] = mapped_column(Float, nullable=False)  # seconds
    score_awarded: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # ── Relationships ─────────────────────────────────────────────────────────
    user: Mapped["User"] = relationship("User", back_populates="attempts")  # type: ignore[name-defined]
    question: Mapped["Question"] = relationship("Question", back_populates="attempts")  # type: ignore[name-defined]

    def __repr__(self) -> str:
        return f"<Attempt id={self.id} user={self.user_id} correct={self.is_correct}>"
