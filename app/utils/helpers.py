"""
Synapse – General Utility Helpers
"""
import uuid
from datetime import UTC, datetime

from app.utils.constants import RANK_TIER_THRESHOLDS
from app.utils.enums import RankTier


def utcnow() -> datetime:
    """Return current UTC datetime (timezone-aware)."""
    return datetime.now(UTC)


def new_uuid() -> uuid.UUID:
    return uuid.uuid4()


def get_rank_tier(elo: int) -> RankTier:
    """Map an ELO rating to the appropriate rank tier."""
    for tier, (low, high) in RANK_TIER_THRESHOLDS.items():
        if low <= elo <= high:
            return RankTier(tier)
    return RankTier.BRONZE


def weekly_leaderboard_key(year: int, week: int) -> str:
    """Generate a Redis key for the weekly leaderboard."""
    return f"leaderboard:weekly:{year}:{week:02d}"


def topic_leaderboard_key(topic: str) -> str:
    return f"leaderboard:topic:{topic}"


def mask_email(email: str) -> str:
    """Return a privacy-masked version of an email (for logs)."""
    local, domain = email.split("@", 1)
    return f"{local[:2]}***@{domain}"
