"""
Synapse – User Schemas (Pydantic v2)
"""
import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, ConfigDict

from app.utils.enums import RankTier
from app.utils.helpers import get_rank_tier


class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    country: str | None = None
    college: str | None = None


class UserUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=100)
    country: str | None = None
    college: str | None = None
    bio: str | None = None
    avatar_url: str | None = None


class UserPublic(BaseModel):
    """Safe public profile — never exposes password or tokens."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: EmailStr
    country: str | None
    college: str | None
    bio: str | None
    avatar_url: str | None
    elo_rating: int
    is_active: bool
    is_verified: bool
    created_at: datetime


class UserProfile(UserPublic):
    """Extended profile with computed rank tier (for /me endpoint)."""
    rank_tier: RankTier | None = None

    @classmethod
    def from_user(cls, user: UserPublic) -> "UserProfile":
        data = user.model_dump()
        data["rank_tier"] = get_rank_tier(user.elo_rating)
        return cls(**data)
