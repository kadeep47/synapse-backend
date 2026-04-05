"""
Synapse – Quiz Schemas (Pydantic v2)
Covers: session creation, answer submission, session result.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.utils.enums import Difficulty, SessionStatus, SessionType
from app.schemas.question import QuestionPublic, QuestionWithAnswer


class QuizSessionCreate(BaseModel):
    """Request body to start a new quiz session."""
    session_type: SessionType = SessionType.PRACTICE
    topics: list[str] | None = None            # None = any topic
    difficulty: Difficulty | None = None        # None = adaptive
    question_count: int = Field(10, ge=1, le=50)
    time_limit_seconds: int | None = None       # Required for speedrun


class QuizSessionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_type: SessionType
    status: SessionStatus
    current_index: int
    total_questions: int
    score: float
    created_at: datetime


class AnswerSubmit(BaseModel):
    """User's answer to a question within a session."""
    session_id: uuid.UUID
    question_id: uuid.UUID
    selected_answers: list[str] = Field(..., min_length=1)
    time_taken: float = Field(..., gt=0)  # seconds


class AnswerResult(BaseModel):
    """Returned immediately after an answer is submitted."""
    is_correct: bool
    correct_answers: list[str]
    score_awarded: float
    cumulative_score: float
    explanation_text: str | None
    next_question: QuestionPublic | None  # None when session is over


class SessionResult(BaseModel):
    """Final result when a session completes."""
    session_id: uuid.UUID
    session_type: SessionType
    total_score: float
    total_questions: int
    correct_count: int
    accuracy: float  # 0.0 – 1.0
    time_taken_seconds: float
    rank_change: int | None  # For speedrun leaderboard impact
