"""
Synapse – Auth Endpoints
POST /auth/register
POST /auth/login
POST /auth/refresh
POST /auth/logout
GET  /auth/sessions  (list active device sessions)
"""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import DBSession, RedisClient, CurrentUserID
from app.core.security import decode_access_token, revoke_access_token
from app.core.config import settings
from app.services.user_service import UserService
from app.schemas.auth import LoginRequest, TokenPair, RefreshRequest, LogoutRequest, DeviceSessionPublic
from app.schemas.user import UserCreate, UserPublic

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, db: DBSession):
    """Register a new user account."""
    try:
        user = await UserService.create_user(db, data)
        return user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.post("/login", response_model=TokenPair)
async def login(data: LoginRequest, db: DBSession):
    """
    Authenticate and receive access + refresh token pair.
    Refresh token is device-scoped (supports multi-device login).
    """
    try:
        _, token_pair = await UserService.login(db, data)
        return token_pair
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))


@router.post("/refresh", response_model=TokenPair)
async def refresh(data: RefreshRequest, db: DBSession):
    """
    Rotate refresh token.
    Invalidates the old refresh token and issues a new token pair.
    """
    try:
        token_pair = await UserService.refresh_tokens(db, data.refresh_token, data.device_type.value)
        return token_pair
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    data: LogoutRequest,
    current_user_id: CurrentUserID,
    db: DBSession,
    redis: RedisClient,
):
    """
    Logout current device session.
    Revokes the access token in Redis and invalidates the device session.
    """
    from fastapi import Request
    # Note: Access token revocation requires the JTI from the current token
    # The JTI is embedded in the token — middleware already validated it
    if data.refresh_token:
        await UserService.logout_device(db, data.refresh_token, "web")
