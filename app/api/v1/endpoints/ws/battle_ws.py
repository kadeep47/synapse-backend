"""
Synapse – Battle WebSocket Handler
WS /ws/battle/{battle_id}

Authentication: JWT passed as ?token= query param
(WebSocket protocol does not support Authorization header natively)

Flow:
  1. Client connects with JWT token
  2. Handler subscribes to the battle's Redis Pub/Sub channel
  3. Incoming messages (answers, heartbeats) are processed
  4. Events are broadcast to both players via Pub/Sub
"""
import json
import uuid
import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
from jose import JWTError

from app.core.security import decode_access_token, is_token_revoked
from app.core.redis import get_redis
from app.sessions.battle_session_manager import BattleSessionManager
from app.schemas.battle import WSAnswerPayload

router = APIRouter()


@router.websocket("/ws/battle/{battle_id}")
async def battle_websocket(
    websocket: WebSocket,
    battle_id: uuid.UUID,
    token: str = Query(...),
):
    """
    Real-time battle WebSocket.
    Authenticate via ?token=<JWT>.
    Subscribe to battle channel and relay events to client.
    """
    # ── Auth ──────────────────────────────────────────────────────────────────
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
    manager = BattleSessionManager(redis)

    # ── Subscribe to battle channel ───────────────────────────────────────────
    pubsub = await manager.subscribe(battle_id)

    # Listener task: forward Pub/Sub messages to this client
    async def listen_to_channel():
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    await websocket.send_text(message["data"])
        except Exception:
            pass

    listen_task = asyncio.create_task(listen_to_channel())

    try:
        # Announce player connected
        await manager.publish(battle_id, "player_connected", {"user_id": user_id})

        # ── Main receive loop ─────────────────────────────────────────────────
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
                event = msg.get("event")
                data = msg.get("data", {})

                if event == "answer_submit":
                    # Broadcast answer event to both players
                    payload_data = WSAnswerPayload(**data)
                    await manager.publish(battle_id, "answer_received", {
                        "user_id": user_id,
                        "question_id": payload_data.question_id,
                        "selected_answers": payload_data.selected_answers,
                        "time_taken": payload_data.time_taken,
                    })

                elif event == "heartbeat":
                    await websocket.send_text(json.dumps({"event": "heartbeat_ack"}))

            except (json.JSONDecodeError, ValueError):
                await websocket.send_text(json.dumps({"event": "error", "data": {"message": "Invalid message format"}}))

    except WebSocketDisconnect:
        await manager.publish(battle_id, "player_disconnected", {"user_id": user_id})
    finally:
        listen_task.cancel()
        await pubsub.unsubscribe()
        await pubsub.aclose()
