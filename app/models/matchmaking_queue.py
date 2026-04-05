"""
Synapse – MatchmakingQueue Model
Tracks users waiting to be paired for a battle.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.utils.enums import QueueStatus
from app.utils.constants import ELO_DEFAULT


class MatchmakingQueue(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Entry in the matchmaking queue.

    A user enters the queue with their current ELO.
    The matchmaking service scans for compatible opponents.
    On match, status → 'matched' and battle_session_id is set.

    ELO range expands over time to reduce wait durations.
    """
    __tablename__ = "matchmaking_queue"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True, unique=True,
    )
    elo_rating: Mapped[int] = mapped_column(Integer, default=ELO_DEFAULT, nullable=False)

    status: Mapped[QueueStatus] = mapped_column(
        SAEnum(QueueStatus, name="queue_status_enum"),
        default=QueueStatus.WAITING,
        nullable=False,
        index=True,
    )

    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    matched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Set when a match is found
    battle_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("battle_sessions.id", ondelete="SET NULL"), nullable=True
    )

    def __repr__(self) -> str:
        return f"<MatchmakingQueue user={self.user_id} elo={self.elo_rating} status={self.status}>"
