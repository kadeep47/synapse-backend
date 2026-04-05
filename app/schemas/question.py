"""
Synapse – Question Schemas (Pydantic v2)
"""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.utils.enums import Difficulty, ExplanationType, TopicTag


class AnswerOption(BaseModel):
    key: str = Field(..., min_length=1, max_length=5)  # e.g. "A", "B"
    text: str = Field(..., min_length=1)


class QuestionCreate(BaseModel):
    question_text: str = Field(..., min_length=10)
    options: list[AnswerOption] = Field(..., min_length=2, max_length=6)
    correct_answers: list[str] = Field(..., min_length=1)  # list of option keys
    difficulty: Difficulty
    topic_tags: list[str] = Field(default_factory=list)
    explanation_text: str | None = None
    explanation_type: ExplanationType = ExplanationType.STATIC
    source: str | None = None


class QuestionPublic(BaseModel):
    """Question returned during a quiz — hides correct_answers."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    question_text: str
    options: list[AnswerOption]
    difficulty: Difficulty
    topic_tags: list[str]


class QuestionWithAnswer(QuestionPublic):
    """Full question including correct answers and explanation (for admin/results)."""
    correct_answers: list[str]
    explanation_text: str | None
    explanation_type: ExplanationType
    source: str | None


class QuestionFilter(BaseModel):
    """Query params for filtering questions."""
    topics: list[str] | None = None
    difficulty: Difficulty | None = None
    count: int = Field(10, ge=1, le=50)
