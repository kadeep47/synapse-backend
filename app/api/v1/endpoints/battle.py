"""
Synapse – Battle Endpoints (REST helpers)
GET  /battle/{id}        (battle session info)
POST /battle/{id}/result (get battle result — future)
These complement the real-time WebSocket battle interface.
"""
import uuid

from fastapi import APIRouter, HTTPException

from app.core.dependencies import DBSession, CurrentUserID
from app.services.battle_service import BattleService
from app.schemas.battle import BattlePublic

router = APIRouter(prefix="/battle", tags=["Battle"])


@router.get("/{battle_id}", response_model=BattlePublic)
async def get_battle(battle_id: uuid.UUID, db: DBSession, _: CurrentUserID):
    """Get battle session details."""
    session = await BattleService.get_by_id(db, battle_id)
    if not session:
        raise HTTPException(status_code=404, detail="Battle session not found")
    return session
