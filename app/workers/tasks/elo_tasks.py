"""
Synapse – ELO ARQ Tasks
Processes battle_finished events and updates player ELO ratings.
"""
import uuid

from sqlalchemy import select

from app.core.database import AsyncSessionFactory
from app.models.user import User
from app.services.elo_service import calculate_elo_change
from app.services.battle_service import BattleService
from app.utils.enums import BattleStatus


async def process_battle_finished(ctx: dict, payload: dict) -> None:
    """
    Triggered by: emit_battle_finished()
    
    Steps:
      1. Load battle session from DB.
      2. Calculate ELO delta for winner/loser.
      3. Persist new ratings to users table.
      4. Create immutable Match record.
      5. Update leaderboard with battle score.
    """
    winner_id = uuid.UUID(payload["winner_id"])
    loser_id = uuid.UUID(payload["loser_id"])
    battle_session_id = uuid.UUID(payload["battle_session_id"])

    async with AsyncSessionFactory() as db:
        # Load battle session
        session = await BattleService.get_by_id(db, battle_session_id)
        if not session:
            return

        # Load both players once to record before/after ELO without a second query
        result = await db.execute(
            select(User).where(User.id.in_([winner_id, loser_id]))
        )
        users = {u.id: u for u in result.scalars().all()}
        winner = users.get(winner_id)
        loser = users.get(loser_id)
        if not winner or not loser:
            return

        elo_before = {winner_id: winner.elo_rating, loser_id: loser.elo_rating}

        winner_delta, loser_delta = calculate_elo_change(winner.elo_rating, loser.elo_rating)
        winner.elo_rating = max(0, winner.elo_rating + winner_delta)
        loser.elo_rating = max(0, loser.elo_rating + loser_delta)
        winner_new_elo, loser_new_elo = winner.elo_rating, loser.elo_rating

        # Record match
        await BattleService.record_match(
            db=db,
            session=session,
            player1_elo_before=elo_before[session.player1_id],
            player2_elo_before=elo_before[session.player2_id],
            player1_elo_after=winner_new_elo if session.player1_id == winner_id else loser_new_elo,
            player2_elo_after=winner_new_elo if session.player2_id == winner_id else loser_new_elo,
        )

        # Transition battle to completed
        await BattleService.transition(db, session, BattleStatus.COMPLETED)

        await db.commit()


async def process_elo_update(ctx: dict, payload: dict) -> None:
    """
    Generic ELO update hook for non-battle ELO adjustments.
    Placeholder for future skill-based rating adjustments.
    """
    pass  # Future use
