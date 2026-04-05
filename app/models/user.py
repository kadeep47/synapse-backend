"""
Synapse – User and DeviceSession Models
"""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.utils.constants import ELO_DEFAULT


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Core user profile.
    ELO starts at 1000 and is updated by the ELO service after battles.
    """
    __tablename__ = "users"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(Text, nullable=False)
    country: Mapped[str | None] = mapped_column(String(100))
    college: Mapped[str | None] = mapped_column(String(200))
    bio: Mapped[str | None] = mapped_column(Text)
    avatar_url: Mapped[str | None] = mapped_column(Text)
    elo_rating: Mapped[int] = mapped_column(Integer, default=ELO_DEFAULT, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ── Relationships ─────────────────────────────────────────────────────────
    device_sessions: Mapped[list["DeviceSession"]] = relationship(
        "DeviceSession", back_populates="user", cascade="all, delete-orphan"
    )
    attempts: Mapped[list["Attempt"]] = relationship(  # type: ignore[name-defined]
        "Attempt", back_populates="user"
    )
    quiz_sessions: Mapped[list["QuizSession"]] = relationship(  # type: ignore[name-defined]
        "QuizSession", back_populates="user"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} elo={self.elo_rating}>"


class DeviceSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Tracks per-device refresh tokens.
    Enables multi-device login with independent session invalidation.
    """
    __tablename__ = "device_sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    device_type: Mapped[str] = mapped_column(String(30), nullable=False)  # web | mobile_ios | android
    device_label: Mapped[str | None] = mapped_column(String(200))          # e.g. "iPhone 15"
    refresh_token_hash: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # ── Relationships ─────────────────────────────────────────────────────────
    user: Mapped["User"] = relationship("User", back_populates="device_sessions")

    def __repr__(self) -> str:
        return f"<DeviceSession id={self.id} user_id={self.user_id} device={self.device_type}>"
