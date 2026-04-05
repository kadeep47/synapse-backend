"""
Synapse – WebSocket Router
Mounts all WebSocket handlers under /api/v1/ws
"""
from fastapi import APIRouter

from app.api.v1.endpoints.ws import battle_ws, matchmaking_ws

ws_router = APIRouter()

ws_router.include_router(battle_ws.router)
ws_router.include_router(matchmaking_ws.router)
