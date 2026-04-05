"""
Synapse – API v1 REST Router
Mounts all REST endpoint routers under /api/v1
"""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    users,
    questions,
    quiz,
    leaderboard,
    analytics,
    battle,
    elo,
)

router = APIRouter(prefix="/api/v1")

router.include_router(auth.router)
router.include_router(users.router)
router.include_router(questions.router)
router.include_router(quiz.router)
router.include_router(leaderboard.router)
router.include_router(analytics.router)
router.include_router(battle.router)
router.include_router(elo.router)
