"""Focus interruption model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import FocusInterruptionCategory, enum_values

if TYPE_CHECKING:
    from app.models.focus_session import FocusSession
    from app.models.user import User


class FocusInterruption(Base):
    """One recorded distraction during a focus session."""

    __tablename__ = "focus_interruptions"
    __table_args__ = (
        Index("ix_focus_interruptions_session_id", "session_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[int] = mapped_column(
        ForeignKey("focus_sessions.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[FocusInterruptionCategory] = mapped_column(
        Enum(
            FocusInterruptionCategory,
            name="focus_interruption_category",
            native_enum=True,
            values_callable=enum_values,
        ),
        nullable=False,
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="focus_interruptions")
    session: Mapped["FocusSession"] = relationship(back_populates="interruptions")
