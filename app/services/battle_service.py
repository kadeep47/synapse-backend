"""
Synapse – Battle Service (Placeholder — WebSocket-ready)
Manages live battle state transitions.
Real logic lives in BattleSessionManager (Redis Pub/Sub).
This service handles DB-level battle record operations.
"""
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.battle_session import BattleSession
from app.models.match import Match
from app.utils.enums import BattleStatus


class BattleService:

    @staticmethod
    async def create_session(
        db: AsyncSession,
        player1_id: uuid.UUID,
        player2_id: uuid.UUID,
        question_ids: list[str],
        config: dict | None = None,
    ) -> BattleSession:
        """
        Create a battle session record in DB.
        Scores initialized to 0 for both players.
        """
        session = BattleSession(
            player1_id=player1_id,
            player2_id=player2_id,
            question_ids=question_ids,
            scores={"player1": 0.0, "player2": 0.0},
            status=BattleStatus.WAITING,
            config=config or {},
        )
        db.add(session)
        await db.flush()
        return session

    @staticmethod
    async def get_by_id(db: AsyncSession, session_id: uuid.UUID) -> BattleSession | None:
        result = await db.execute(
            select(BattleSession).where(BattleSession.id == session_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def transition(
        db: AsyncSession,
        session: BattleSession,
        new_status: BattleStatus,
    ) -> BattleSession:
        """
        Safe state transition for a battle session.
        Valid transitions:
          waiting → active
          active → scoring
          scoring → completed
          any → cancelled
        """
        valid_transitions = {
            BattleStatus.WAITING: [BattleStatus.ACTIVE, BattleStatus.CANCELLED],
            BattleStatus.ACTIVE: [BattleStatus.SCORING, BattleStatus.CANCELLED],
            BattleStatus.SCORING: [BattleStatus.COMPLETED],
            BattleStatus.COMPLETED: [],
            BattleStatus.CANCELLED: [],
        }
        if new_status not in valid_transitions.get(session.status, []):
            raise ValueError(
                f"Invalid transition: {session.status} → {new_status}"
            )
        session.status = new_status
        return session

    @staticmethod
    async def record_match(
        db: AsyncSession,
        session: BattleSession,
        player1_elo_before: int,
        player2_elo_before: int,
        player1_elo_after: int,
        player2_elo_after: int,
    ) -> Match:
        """Create an immutable Match record from a completed BattleSession."""
        match = Match(
            battle_session_id=session.id,
            player1_id=session.player1_id,
            player2_id=session.player2_id,
            winner_id=session.winner_id,
            player1_score=session.scores.get("player1", 0.0),
            player2_score=session.scores.get("player2", 0.0),
            player1_elo_before=player1_elo_before,
            player2_elo_before=player2_elo_before,
            player1_elo_after=player1_elo_after,
            player2_elo_after=player2_elo_after,
        )
        db.add(match)
        await db.flush()
        return match
