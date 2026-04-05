"""
Synapse – ELO Service
Pure deterministic ELO calculation.
Default rating: 1000. K-factor: 32.

Design principles:
  - calculate_elo_change() is a pure function (no DB, no side effects)
  - update_ratings() is the async DB mutation entrypoint
  - Triggered by ARQ worker after battle_finished event
"""
import uuid
import math

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.user import User
from app.utils.enums import RankTier
from app.utils.helpers import get_rank_tier


def calculate_expected_score(rating_a: int, rating_b: int) -> float:
    """
    Standard ELO expected score for player A against player B.
    Returns a probability between 0 and 1.
    """
    return 1 / (1 + math.pow(10, (rating_b - rating_a) / 400))


def calculate_elo_change(
    winner_rating: int,
    loser_rating: int,
    k_factor: int | None = None,
) -> tuple[int, int]:
    """
    Calculate ELO delta for winner and loser.

    Returns:
        (winner_delta, loser_delta) — both are positive/negative integers.

    Example:
        winner gains +15 → loser loses -15 (symmetric)
    """
    k = k_factor or settings.elo_k_factor
    expected_winner = calculate_expected_score(winner_rating, loser_rating)
    expected_loser = 1 - expected_winner

    winner_delta = round(k * (1 - expected_winner))
    loser_delta = round(k * (0 - expected_loser))

    return winner_delta, loser_delta


async def update_ratings(
    db: AsyncSession,
    winner_id: uuid.UUID,
    loser_id: uuid.UUID,
) -> tuple[int, int]:
    """
    Fetch both users, compute ELO change, persist new ratings.

    Returns:
        (winner_new_elo, loser_new_elo)

    Called by: ARQ worker after battle_finished event.
    """
    result = await db.execute(
        select(User).where(User.id.in_([winner_id, loser_id]))
    )
    users = {u.id: u for u in result.scalars().all()}

    winner = users.get(winner_id)
    loser = users.get(loser_id)

    if not winner or not loser:
        raise ValueError("One or both users not found for ELO update")

    winner_delta, loser_delta = calculate_elo_change(winner.elo_rating, loser.elo_rating)

    winner.elo_rating = max(0, winner.elo_rating + winner_delta)
    loser.elo_rating = max(0, loser.elo_rating + loser_delta)

    return winner.elo_rating, loser.elo_rating


def get_tier(elo: int) -> RankTier:
    """Convenience wrapper to get rank tier from ELO."""
    return get_rank_tier(elo)
