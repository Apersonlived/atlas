"""Per-account planning and commitment settings."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class CommitmentSettings(Base):
    """Limits, preferences, and momentum state for one account.

    A missing row means the account has not changed the defaults yet; the
    service layer creates it on first read so defaults stay in one place.
    """

    __tablename__ = "commitment_settings"
    __table_args__ = (
        CheckConstraint(
            "active_project_limit > 0", name="active_project_limit_positive"
        ),
        CheckConstraint(
            "daily_capacity_minutes > 0", name="daily_capacity_minutes_positive"
        ),
        CheckConstraint(
            "week_start >= 0 AND week_start <= 6",
            name="week_start_range",
        ),
        CheckConstraint(
            "length(trim(timezone)) > 0", name="timezone_not_empty"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    active_project_limit: Mapped[int] = mapped_column(
        Integer, nullable=False, default=3, server_default="3"
    )
    daily_capacity_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=180, server_default="180"
    )
    momentum_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    timezone: Mapped[str] = mapped_column(
        String(64), nullable=False, default="UTC", server_default="UTC"
    )
    week_start: Mapped[int] = mapped_column(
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

    user: Mapped["User"] = relationship(back_populates="commitment_settings")
