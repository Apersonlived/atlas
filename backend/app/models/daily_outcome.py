"""Derived daily outcome used by momentum and the private streak."""

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import DailyOutcomeState, enum_values

if TYPE_CHECKING:
    from app.models.user import User


class DailyOutcome(Base):
    """The quiet result of one day, derived from plans and rest declarations."""

    __tablename__ = "daily_outcomes"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "outcome_date", name="uq_daily_outcomes_user_date"
        ),
        CheckConstraint("freezes_earned >= 0", name="freezes_earned_non_negative"),
        CheckConstraint("freezes_used >= 0", name="freezes_used_non_negative"),
        Index("ix_daily_outcomes_user_id_outcome_date", "user_id", "outcome_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    outcome_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    state: Mapped[DailyOutcomeState] = mapped_column(
        Enum(
            DailyOutcomeState,
            name="daily_outcome_state",
            native_enum=True,
            values_callable=enum_values,
        ),
        nullable=False,
    )
    freezes_earned: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    freezes_used: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="daily_outcomes")
