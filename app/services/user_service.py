"""
Synapse – User Service
Handles registration, authentication, profile management.
Business logic only — no route handling.
"""
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    hash_refresh_token,
    verify_refresh_token,
)
from app.models.user import User, DeviceSession
from app.schemas.user import UserCreate, UserUpdate
from app.schemas.auth import LoginRequest, TokenPair
from app.core.config import settings


class UserService:

    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreate) -> User:
        """Register a new user. Raises ValueError on duplicate email."""
        existing = await db.execute(select(User).where(User.email == data.email))
        if existing.scalar_one_or_none():
            raise ValueError(f"Email already registered: {data.email}")

        user = User(
            name=data.name,
            email=data.email,
            hashed_password=hash_password(data.password),
            country=data.country,
            college=data.college,
        )
        db.add(user)
        await db.flush()  # Get ID without committing
        return user

    @staticmethod
    async def get_by_id(db: AsyncSession, user_id: uuid.UUID) -> User | None:
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_email(db: AsyncSession, email: str) -> User | None:
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    @staticmethod
    async def login(db: AsyncSession, data: LoginRequest) -> tuple[User, TokenPair]:
        """
        Authenticate a user and issue a token pair.
        Creates a new DeviceSession for this device.
        """
        user = await UserService.get_by_email(db, data.email)
        if not user or not verify_password(data.password, user.hashed_password):
            raise ValueError("Invalid credentials")
        if not user.is_active:
            raise ValueError("Account is inactive")

        access_token = create_access_token(user.id)
        refresh_token = create_refresh_token()

        # Store device session with hashed refresh token
        session = DeviceSession(
            user_id=user.id,
            device_type=data.device_type,
            device_label=data.device_label,
            refresh_token_hash=hash_refresh_token(refresh_token),
            last_used_at=datetime.now(UTC),
        )
        db.add(session)

        token_pair = TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.access_token_expire_minutes * 60,
        )
        return user, token_pair

    @staticmethod
    async def refresh_tokens(
        db: AsyncSession, raw_refresh_token: str, device_type: str
    ) -> TokenPair:
        """
        Rotate refresh tokens:
        - Validate raw token against stored hash.
        - Revoke old device session.
        - Issue new token pair.
        """
        # Find matching active device sessions
        result = await db.execute(
            select(DeviceSession).where(
                DeviceSession.is_active == True,  # noqa: E712
                DeviceSession.device_type == device_type,
            )
        )
        sessions = result.scalars().all()

        matched_session: DeviceSession | None = None
        for session in sessions:
            if verify_refresh_token(raw_refresh_token, session.refresh_token_hash):
                matched_session = session
                break

        if not matched_session:
            raise ValueError("Invalid or expired refresh token")

        # Rotate: revoke old, issue new
        matched_session.is_active = False
        matched_session.last_used_at = datetime.now(UTC)

        new_refresh = create_refresh_token()
        new_access = create_access_token(matched_session.user_id)

        new_session = DeviceSession(
            user_id=matched_session.user_id,
            device_type=matched_session.device_type,
            device_label=matched_session.device_label,
            refresh_token_hash=hash_refresh_token(new_refresh),
            last_used_at=datetime.now(UTC),
        )
        db.add(new_session)

        return TokenPair(
            access_token=new_access,
            refresh_token=new_refresh,
            expires_in=settings.access_token_expire_minutes * 60,
        )

    @staticmethod
    async def update_profile(db: AsyncSession, user: User, data: UserUpdate) -> User:
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)
        return user

    @staticmethod
    async def logout_device(
        db: AsyncSession, raw_refresh_token: str, device_type: str
    ) -> None:
        """Invalidate a specific device session."""
        result = await db.execute(
            select(DeviceSession).where(
                DeviceSession.is_active == True,  # noqa: E712
                DeviceSession.device_type == device_type,
            )
        )
        for session in result.scalars().all():
            if verify_refresh_token(raw_refresh_token, session.refresh_token_hash):
                session.is_active = False
                return
