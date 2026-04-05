"""
Synapse – Leaderboard Endpoints
GET /leaderboard/global
GET /leaderboard/weekly
GET /leaderboard/topic/{topic}
GET /leaderboard/me          (current user's rank across all boards)
"""
from fastapi import APIRouter, Query

from app.core.dependencies import RedisClient, CurrentUserID
from app.core.config import settings
from app.services.leaderboard_service import LeaderboardService
from app.utils.helpers import weekly_leaderboard_key, topic_leaderboard_key
from datetime import UTC, datetime

router = APIRouter(prefix="/leaderboard", tags=["Leaderboard"])


@router.get("/global")
async def global_leaderboard(redis: RedisClient, top: int = Query(100, ge=1, le=500)):
    """Top N players on the all-time global leaderboard."""
    svc = LeaderboardService(redis)
    return {"leaderboard": await svc.get_global_top(top)}


@router.get("/weekly")
async def weekly_leaderboard(redis: RedisClient, top: int = Query(100, ge=1, le=500)):
    """Top N players for the current week."""
    svc = LeaderboardService(redis)
    return {"leaderboard": await svc.get_weekly_top(top)}


@router.get("/topic/{topic}")
async def topic_leaderboard(topic: str, redis: RedisClient, top: int = Query(100, ge=1, le=500)):
    """Top N players for a specific medical topic."""
    svc = LeaderboardService(redis)
    return {"topic": topic, "leaderboard": await svc.get_topic_top(topic, top)}


@router.get("/me")
async def my_ranks(current_user_id: CurrentUserID, redis: RedisClient):
    """Return the authenticated user's rank and score on global and weekly boards."""
    svc = LeaderboardService(redis)
    now = datetime.now(UTC)
    weekly_key = weekly_leaderboard_key(now.year, now.isocalendar().week)

    global_rank = await svc.get_user_rank(settings.leaderboard_global_key, current_user_id)
    global_score = await svc.get_user_score(settings.leaderboard_global_key, current_user_id)
    weekly_rank = await svc.get_user_rank(weekly_key, current_user_id)
    weekly_score = await svc.get_user_score(weekly_key, current_user_id)

    return {
        "user_id": current_user_id,
        "global": {"rank": global_rank, "score": global_score},
        "weekly": {"rank": weekly_rank, "score": weekly_score},
    }
