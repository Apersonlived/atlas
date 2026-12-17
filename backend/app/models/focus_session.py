"""Focus session model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import FocusSessionStatus, enum_values

if TYPE_CHECKING:
    from app.models.focus_interruption import FocusInterruption
    from app.models.task import Task
    from app.models.user import User


class FocusSession(Base):
    """A task-linked focus session; open rows block starting another."""

    __tablename__ = "focus_sessions"
    __table_args__ = (
        CheckConstraint(
            "length(trim(task_title)) > 0",
            name="ck_focus_sessions_task_title_not_empty",
        ),
        CheckConstraint(
            "planned_minutes IS NULL OR planned_minutes > 0",
            name="ck_focus_sessions_planned_minutes_positive",
        ),
        CheckConstraint(
            "paused_seconds >= 0",
            name="ck_focus_sessions_paused_seconds_non_negative",
        ),
        CheckConstraint(
            "actual_seconds IS NULL OR actual_seconds >= 0",
            name="ck_focus_sessions_actual_seconds_non_negative",
        ),
        CheckConstraint(
            "ended_at IS NULL OR ended_at >= started_at",
            name="ck_focus_sessions_ended_after_started",
        ),
        CheckConstraint(
            "("
            "status::text = 'active' AND ended_at IS NULL "
            "AND actual_seconds IS NULL AND paused_at IS NULL"
            ") OR ("
            "status::text = 'paused' AND ended_at IS NULL "
            "AND actual_seconds IS NULL AND paused_at IS NOT NULL"
            ") OR ("
            "status::text IN ('completed', 'abandoned') "
            "AND ended_at IS NOT NULL AND actual_seconds IS NOT NULL "
            "AND paused_at IS NULL"
            ")",
            name="ck_focus_sessions_status_consistent",
        ),
        Index("ix_focus_sessions_user_id_started_at", "user_id", "started_at"),
        Index(
            "uq_focus_sessions_one_open_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("status IN ('active', 'paused')"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True
    )
    task_title: Mapped[str] = mapped_column(String(200), nullable=False)
    planned_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[FocusSessionStatus] = mapped_column(
        Enum(
            FocusSessionStatus,
            name="focus_session_status",
            native_enum=True,
            values_callable=enum_values,
        ),
        nullable=False,
        default=FocusSessionStatus.ACTIVE,
        server_default=FocusSessionStatus.ACTIVE.value,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    paused_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    paused_seconds: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    actual_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    closing_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="focus_sessions")
    task: Mapped["Task | None"] = relationship(back_populates="focus_sessions")
    interruptions: Mapped[list["FocusInterruption"]] = relationship(
        back_populates="session",
        order_by="FocusInterruption.id",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
