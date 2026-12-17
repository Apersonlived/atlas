"""Account model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.calendar import CalendarEvent, CalendarFeed
    from app.models.commitment import CommitmentSettings
    from app.models.daily_outcome import DailyOutcome
    from app.models.daily_plan import DailyPlan
    from app.models.focus_interruption import FocusInterruption
    from app.models.focus_session import FocusSession
    from app.models.idea import Idea
    from app.models.notification import NotificationLog, NotificationSettings
    from app.models.project import Project
    from app.models.reflection import Reflection
    from app.models.session import Session
    from app.models.task import Task


class User(Base):
    """An account that owns all of its data."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    projects: Mapped[list["Project"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    sessions: Mapped[list["Session"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    daily_plans: Mapped[list["DailyPlan"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    daily_outcomes: Mapped[list["DailyOutcome"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    commitment_settings: Mapped["CommitmentSettings | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    ideas: Mapped[list["Idea"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    focus_sessions: Mapped[list["FocusSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    focus_interruptions: Mapped[list["FocusInterruption"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    reflections: Mapped[list["Reflection"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    calendar_feed: Mapped["CalendarFeed | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    calendar_events: Mapped[list["CalendarEvent"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    notification_settings: Mapped["NotificationSettings | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    notification_logs: Mapped[list["NotificationLog"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
