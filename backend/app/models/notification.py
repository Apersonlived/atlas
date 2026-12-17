"""Per-account notification settings and delivery log."""

from datetime import date, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import (
    NotificationChannel,
    NotificationEventType,
    NotificationStatus,
    enum_values,
)

if TYPE_CHECKING:
    from app.models.user import User


class NotificationSettings(Base):
    """Delivery channel, quiet hours, cap, and trigger times for one account."""

    __tablename__ = "notification_settings"
    __table_args__ = (
        CheckConstraint(
            "daily_cap >= 1 AND daily_cap <= 50",
            name="ck_notification_settings_daily_cap_range",
        ),
        UniqueConstraint("user_id", name="uq_notification_settings_user_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    channel: Mapped[NotificationChannel] = mapped_column(
        Enum(
            NotificationChannel,
            name="notification_channel",
            native_enum=True,
            values_callable=enum_values,
        ),
        nullable=False,
        default=NotificationChannel.NTFY,
        server_default=NotificationChannel.NTFY.value,
    )
    destination: Mapped[str | None] = mapped_column(String(255), nullable=True)
    quiet_hours_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    quiet_start: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(22, 0), server_default="22:00:00"
    )
    quiet_end: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(7, 0), server_default="07:00:00"
    )
    daily_cap: Mapped[int] = mapped_column(
        Integer, nullable=False, default=5, server_default="5"
    )
    missing_plan_time: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(9, 0), server_default="09:00:00"
    )
    mit_not_started_time: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(11, 0), server_default="11:00:00"
    )
    due_today_time: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(9, 0), server_default="09:00:00"
    )
    close_out_time: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(19, 0), server_default="19:00:00"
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

    user: Mapped["User"] = relationship(back_populates="notification_settings")


class NotificationLog(Base):
    """One deduplicated delivery attempt per account, event key, and date."""

    __tablename__ = "notification_logs"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "event_key",
            "event_date",
            name="uq_notification_logs_user_event_date",
        ),
        Index(
            "ix_notification_logs_user_id_event_date", "user_id", "event_date"
        ),
        Index(
            "ix_notification_logs_user_id_created_at", "user_id", "created_at"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    event_type: Mapped[NotificationEventType] = mapped_column(
        Enum(
            NotificationEventType,
            name="notification_event_type",
            native_enum=True,
            values_callable=enum_values,
        ),
        nullable=False,
    )
    event_key: Mapped[str] = mapped_column(String(100), nullable=False)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[NotificationStatus] = mapped_column(
        Enum(
            NotificationStatus,
            name="notification_status",
            native_enum=True,
            values_callable=enum_values,
        ),
        nullable=False,
        default=NotificationStatus.PENDING,
        server_default=NotificationStatus.PENDING.value,
    )
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="notification_logs")
