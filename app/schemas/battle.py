"""
Synapse – Battle Schemas (Pydantic v2)
Real-time battle events sent over WebSocket.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel

from app.utils.enums import BattleStatus


class BattleCreate(BaseModel):
    """REST: initiate a battle session (usually triggered by matchmaking)."""
    player1_id: uuid.UUID
    player2_id: uuid.UUID
    question_count: int = 10


class BattlePublic(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    player1_id: uuid.UUID
    player2_id: uuid.UUID | None
    status: BattleStatus
    scores: dict
    current_question_index: int
    created_at: datetime


# ── WebSocket Event Payloads ──────────────────────────────────────────────────

class WSEventType(str):
    BATTLE_START = "battle_start"
    QUESTION_SERVED = "question_served"
    ANSWER_SUBMITTED = "answer_submitted"
    ANSWER_RESULT = "answer_result"
    SCORE_UPDATE = "score_update"
    BATTLE_ENDED = "battle_ended"
    PLAYER_DISCONNECTED = "player_disconnected"
    HEARTBEAT = "heartbeat"


class WSMessage(BaseModel):
    """Envelope for all WebSocket messages."""
    event: str
    data: dict


class WSAnswerPayload(BaseModel):
    """Client sends this when submitting an answer in a battle."""
    question_id: str
    selected_answers: list[str]
    time_taken: float


class WSScoreUpdate(BaseModel):
    """Server broadcasts this after each answer."""
    player1_score: float
    player2_score: float
    current_question_index: int


class WSBattleResult(BaseModel):
    """Broadcast when battle ends."""
    winner_id: str | None
    player1_score: float
    player2_score: float
    player1_elo_change: int
    player2_elo_change: int
