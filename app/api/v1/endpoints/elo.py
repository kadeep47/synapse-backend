"""
Synapse – ELO Endpoints (Placeholder)
GET /elo/me          (my current ELO and rank tier)
GET /elo/{user_id}   (any user's ELO)
"""
import uuid

from fastapi import APIRouter, HTTPException

from app.core.dependencies import DBSession, CurrentUserID
from app.services.user_service import UserService
from app.utils.helpers import get_rank_tier

router = APIRouter(prefix="/elo", tags=["ELO / Ranking"])


@router.get("/me")
async def my_elo(current_user_id: CurrentUserID, db: DBSession):
    """Return the authenticated user's current ELO and rank tier."""
    user = await UserService.get_by_id(db, uuid.UUID(current_user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user_id": str(user.id),
        "elo_rating": user.elo_rating,
        "rank_tier": get_rank_tier(user.elo_rating).value,
    }


@router.get("/{user_id}")
async def user_elo(user_id: uuid.UUID, db: DBSession):
    """Return any user's ELO and rank tier."""
    user = await UserService.get_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user_id": str(user.id),
        "name": user.name,
        "elo_rating": user.elo_rating,
        "rank_tier": get_rank_tier(user.elo_rating).value,
    }
