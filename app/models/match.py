"""
Synapse – Match Model (historical record)
Permanent record of a completed battle (ELO changes, outcome).
"""
import uuid

from sqlalchemy import Float, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Match(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Immutable historical record of a completed battle.
    Created by ELO service after battle_session transitions to 'completed'.
    """
    __tablename__ = "matches"

    battle_session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("battle_sessions.id", ondelete="SET NULL"), nullable=True
    )
    player1_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    player2_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    winner_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    player1_score: Mapped[float] = mapped_column(Float, nullable=False)
    player2_score: Mapped[float] = mapped_column(Float, nullable=False)

    player1_elo_before: Mapped[int] = mapped_column(Integer, nullable=False)
    player2_elo_before: Mapped[int] = mapped_column(Integer, nullable=False)
    player1_elo_after: Mapped[int] = mapped_column(Integer, nullable=False)
    player2_elo_after: Mapped[int] = mapped_column(Integer, nullable=False)

    def __repr__(self) -> str:
        return f"<Match id={self.id} winner={self.winner_id}>"
