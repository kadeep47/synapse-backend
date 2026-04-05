"""
Synapse – Auth Schemas (Pydantic v2)
"""
import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, ConfigDict

from app.utils.enums import DeviceType


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    device_type: DeviceType = DeviceType.WEB
    device_label: str | None = None


class TokenPair(BaseModel):
    """Returned on login or token refresh."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # access token TTL in seconds


class RefreshRequest(BaseModel):
    refresh_token: str
    device_type: DeviceType = DeviceType.WEB


class LogoutRequest(BaseModel):
    """Optionally pass the refresh token to invalidate the specific device session."""
    refresh_token: str | None = None


class DeviceSessionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    device_type: str
    device_label: str | None
    is_active: bool
    last_used_at: datetime | None
    created_at: datetime
