"""Commitment settings schemas."""

from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CommitmentSettingsRead(BaseModel):
    """Planning limits, momentum preference, and regional preferences."""

    model_config = ConfigDict(from_attributes=True)

    active_project_limit: int
    daily_capacity_minutes: int
    momentum_enabled: bool
    timezone: str
    week_start: int


class CommitmentSettingsUpdate(BaseModel):
    """Partial update for commitment settings."""

    active_project_limit: int | None = Field(default=None, gt=0, le=50)
    daily_capacity_minutes: int | None = Field(default=None, gt=0, le=1440)
    momentum_enabled: bool | None = None
    timezone: str | None = Field(default=None, max_length=64)
    week_start: int | None = Field(default=None, ge=0, le=6)

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Timezone cannot be null.")
        cleaned = value.strip()
        try:
            ZoneInfo(cleaned)
        except Exception as exc:
            raise ValueError("Unknown time zone.") from exc
        return cleaned

    @field_validator(
        "active_project_limit",
        "daily_capacity_minutes",
        "momentum_enabled",
        "week_start",
    )
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("This field cannot be null.")
        return value
