"""
Synapse – User Endpoints
GET  /users/me
PUT  /users/me
GET  /users/{user_id}   (public profile)
GET  /users/me/sessions (active device sessions)
"""
import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.dependencies import DBSession, CurrentUserID
from app.models.user import User, DeviceSession
from app.services.user_service import UserService
from app.schemas.user import UserPublic, UserUpdate, UserProfile
from app.schemas.auth import DeviceSessionPublic

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserProfile)
async def get_my_profile(current_user_id: CurrentUserID, db: DBSession):
    """Get the authenticated user's full profile with rank tier."""
    user = await UserService.get_by_id(db, uuid.UUID(current_user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    public = UserPublic.model_validate(user)
    return UserProfile.from_user(public)


@router.put("/me", response_model=UserPublic)
async def update_my_profile(
    data: UserUpdate,
    current_user_id: CurrentUserID,
    db: DBSession,
):
    """Update the authenticated user's profile fields."""
    user = await UserService.get_by_id(db, uuid.UUID(current_user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user = await UserService.update_profile(db, user, data)
    return user


@router.get("/me/sessions", response_model=list[DeviceSessionPublic])
async def get_my_sessions(current_user_id: CurrentUserID, db: DBSession):
    """List all active device sessions for the current user."""
    result = await db.execute(
        select(DeviceSession).where(
            DeviceSession.user_id == uuid.UUID(current_user_id),
            DeviceSession.is_active == True,  # noqa: E712
        )
    )
    return result.scalars().all()


@router.get("/{user_id}", response_model=UserPublic)
async def get_user_profile(user_id: uuid.UUID, db: DBSession):
    """Get a public profile of any user by ID."""
    user = await UserService.get_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user
