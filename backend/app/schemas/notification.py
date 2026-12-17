"""Notification settings, delivery log, and dispatch schemas."""

from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import (
    NotificationChannel,
    NotificationEventType,
    NotificationStatus,
)


def _clean_destination(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if any(ord(char) < 32 for char in cleaned):
        raise ValueError("Destination contains invalid characters.")
    return cleaned


class NotificationSettingsRead(BaseModel):
    """Per-account notification configuration."""

    model_config = ConfigDict(from_attributes=True)

    enabled: bool
    channel: NotificationChannel
    destination: str | None
    quiet_hours_enabled: bool
    quiet_start: time
    quiet_end: time
    daily_cap: int
    missing_plan_time: time
    mit_not_started_time: time
    due_today_time: time
    close_out_time: time


class NotificationSettingsUpdate(BaseModel):
    """Partial update for notification preferences."""

    enabled: bool | None = None
    channel: NotificationChannel | None = None
    destination: str | None = Field(default=None, max_length=255)
    quiet_hours_enabled: bool | None = None
    quiet_start: time | None = None
    quiet_end: time | None = None
    daily_cap: int | None = Field(default=None, ge=1, le=50)
    missing_plan_time: time | None = None
    mit_not_started_time: time | None = None
    due_today_time: time | None = None
    close_out_time: time | None = None

    @field_validator("destination")
    @classmethod
    def validate_destination(cls, value: str | None) -> str | None:
        return _clean_destination(value)

    @field_validator(
        "enabled",
        "channel",
        "quiet_hours_enabled",
        "quiet_start",
        "quiet_end",
        "daily_cap",
        "missing_plan_time",
        "mit_not_started_time",
        "due_today_time",
        "close_out_time",
    )
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("This field cannot be null.")
        return value


class NotificationLogRead(BaseModel):
    """One recorded notification outcome for the current account."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: NotificationEventType
    event_key: str
    event_date: date
    status: NotificationStatus
    detail: str | None
    created_at: datetime


class NotificationDispatchRead(BaseModel):
    """Summary returned to the scheduler after one dispatch pass."""

    users_checked: int
    sent: int
    skipped: int
    failed: int
    deduplicated: int


class NotificationTestRead(BaseModel):
    """Result of an on-demand test delivery."""

    status: NotificationStatus
    detail: str
