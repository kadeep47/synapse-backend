"""
Synapse – Question Model
Supports multi-answer questions, multi-topic tagging, and AI-ready explanations.
"""
import uuid

from sqlalchemy import Enum as SAEnum, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.utils.enums import Difficulty, ExplanationType


class Question(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    A quiz question.

    `options` is a JSONB list of answer choices:
        [{"key": "A", "text": "..."}]

    `correct_answers` is a JSONB list of correct option keys:
        ["A"]  (single correct) or ["A", "C"]  (multi-correct)

    `topic_tags` is a JSONB list of TopicTag strings for multi-topic support.

    `explanation_type` controls whether explanation is static text or LLM-generated.
    """
    __tablename__ = "questions"

    question_text: Mapped[str] = mapped_column(Text, nullable=False)

    # JSONB allows flexible schema and efficient querying in PostgreSQL
    options: Mapped[dict] = mapped_column(JSONB, nullable=False)
    # e.g. [{"key": "A", "text": "Option A text"}, ...]

    correct_answers: Mapped[list] = mapped_column(JSONB, nullable=False)
    # e.g. ["A"] or ["A", "C"] for multi-correct

    difficulty: Mapped[Difficulty] = mapped_column(
        SAEnum(Difficulty, name="difficulty_enum"), nullable=False, index=True
    )

    topic_tags: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    # e.g. ["pharmacology", "medicine"] — multi-tag support

    explanation_text: Mapped[str | None] = mapped_column(Text)
    explanation_type: Mapped[ExplanationType] = mapped_column(
        SAEnum(ExplanationType, name="explanation_type_enum"),
        default=ExplanationType.STATIC,
        nullable=False,
    )

    # Source / audit
    source: Mapped[str | None] = mapped_column(String(300))  # e.g. "USMLE Step 1 2023"
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    # ── Relationships ─────────────────────────────────────────────────────────
    attempts: Mapped[list["Attempt"]] = relationship(  # type: ignore[name-defined]
        "Attempt", back_populates="question"
    )

    def __repr__(self) -> str:
        return f"<Question id={self.id} difficulty={self.difficulty}>"
