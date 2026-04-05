"""
Synapse – Matchmaking WebSocket Handler
WS /ws/matchmaking

Flow:
  1. Client connects with JWT
  2. Added to Redis matchmaking queue
  3. Server polls for match
  4. On match found → notify client with battle_session_id
  5. Client disconnects → removed from queue
"""
import json
import asyncio
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
from jose import JWTError

from app.core.security import decode_access_token, is_token_revoked
from app.core.redis import get_redis
from app.sessions.matchmaking_manager import MatchmakingManager
from app.utils.constants import MATCHMAKING_ELO_RANGE_INITIAL, MATCHMAKING_ELO_RANGE_EXPAND

router = APIRouter()

POLL_INTERVAL_SECONDS = 2
MAX_WAIT_SECONDS = 60


@router.websocket("/ws/matchmaking")
async def matchmaking_websocket(
    websocket: WebSocket,
    token: str = Query(...),
    elo: int = Query(1000),
):
    """
    Matchmaking WebSocket.
    Client connects and waits to be paired. Server polls queue every 2 seconds.
    """
    redis = get_redis()
    try:
        payload = decode_access_token(token)
        user_id = payload["sub"]
        jti = payload.get("jti", "")
        if await is_token_revoked(redis, jti):
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    except JWTError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    manager = MatchmakingManager(redis)
    await manager.enqueue(user_id, elo)
    await websocket.send_text(json.dumps({"event": "queue_joined", "data": {"position": await manager.queue_size()}}))

    elapsed = 0
    elo_range = MATCHMAKING_ELO_RANGE_INITIAL

    try:
        while elapsed < MAX_WAIT_SECONDS:
            await asyncio.sleep(POLL_INTERVAL_SECONDS)
            elapsed += POLL_INTERVAL_SECONDS

            # Expand ELO range every 10 seconds
            if elapsed % 10 == 0:
                elo_range += MATCHMAKING_ELO_RANGE_EXPAND

            opponent = await manager.find_opponent(user_id, elo, elo_range)
            if opponent:
                # Remove both from queue
                await manager.dequeue(user_id)
                await manager.dequeue(opponent["user_id"])

                # Notify this client — battle_id would be created here in full impl
                battle_id = str(uuid.uuid4())  # Placeholder — real impl creates BattleSession
                await websocket.send_text(json.dumps({
                    "event": "match_found",
                    "data": {
                        "battle_id": battle_id,
                        "opponent_id": opponent["user_id"],
                        "opponent_elo": opponent["elo"],
                    }
                }))
                break

            await websocket.send_text(json.dumps({
                "event": "queue_status",
                "data": {"wait_seconds": elapsed, "elo_range": elo_range}
            }))
        else:
            # Timeout — bot match fallback
            await manager.dequeue(user_id)
            await websocket.send_text(json.dumps({
                "event": "bot_matched",
                "data": {"message": "No opponent found, matched with a bot"}
            }))

    except WebSocketDisconnect:
        await manager.dequeue(user_id)
