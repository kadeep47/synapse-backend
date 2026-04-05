"""
Synapse – BattleSession Model
Represents a live real-time battle between two players.
This is a state machine, not just a record.

States: waiting → active → scoring → completed | cancelled
"""
import uuid

from sqlalchemy import Enum as SAEnum, Float, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.utils.enums import BattleStatus


class BattleSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    A live battle session between player1 and player2.

    `scores` JSONB stores running scores per player:
        {"player1": 30, "player2": 20}

    `question_ids` is the shared question list for this battle.

    `elo_changes` records the ELO delta after completion:
        {"player1": +15, "player2": -15}
    """
    __tablename__ = "battle_sessions"

    player1_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    player2_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    status: Mapped[BattleStatus] = mapped_column(
        SAEnum(BattleStatus, name="battle_status_enum"),
        default=BattleStatus.WAITING,
        nullable=False,
        index=True,
    )

    question_ids: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    current_question_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    scores: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    # {"player1": 0.0, "player2": 0.0}

    winner_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    elo_changes: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    # {"player1": +15, "player2": -15}

    # Battle config: question count, time per question, etc.
    config: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    def __repr__(self) -> str:
        return f"<BattleSession id={self.id} status={self.status}>"
