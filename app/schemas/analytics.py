"""
Synapse – Analytics Schemas (Pydantic v2)
"""
from pydantic import BaseModel


class TopicStats(BaseModel):
    topic: str
    total_attempts: int
    correct_attempts: int
    accuracy: float  # 0.0–1.0
    average_time_seconds: float


class UserAnalytics(BaseModel):
    """Aggregated analytics for a user."""
    total_attempts: int
    total_correct: int
    overall_accuracy: float
    average_time_seconds: float
    topic_stats: list[TopicStats]
    weak_topics: list[str]   # Topics below 50% accuracy
    strong_topics: list[str] # Topics above 80% accuracy
    quiz_sessions_completed: int
    battles_played: int
    battles_won: int


class MatchmakingSchema(BaseModel):
    user_id: str
    elo_rating: int
    status: str
    queue_position: int | None = None
    estimated_wait_seconds: int | None = None
