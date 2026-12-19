"""Focus session and interruption request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import FocusInterruptionCategory, FocusSessionStatus


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class FocusSessionStart(BaseModel):
    """Payload for starting a focus session on an owned task."""

    task_id: int = Field(gt=0)
    planned_minutes: int | None = Field(default=None, gt=0, le=1440)


class FocusEndRequest(BaseModel):
    """Optional closing note when finishing or abandoning a session."""

    note: str | None = Field(default=None, max_length=2000)

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class FocusInterruptionCreate(BaseModel):
    """Payload for recording an interruption."""

    category: FocusInterruptionCategory
    note: str | None = Field(default=None, max_length=1000)

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class FocusInterruptionRead(BaseModel):
    """One recorded interruption."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    category: FocusInterruptionCategory
    note: str | None
    created_at: datetime
    updated_at: datetime


class FocusSessionRead(BaseModel):
    """A focus session with its derived timer state and interruptions."""

    id: int
    task_id: int | None
    task_title: str
    planned_minutes: int | None
    status: FocusSessionStatus
    started_at: datetime
    ended_at: datetime | None
    paused_at: datetime | None
    paused_seconds: int
    actual_seconds: int | None
    closing_note: str | None
    elapsed_seconds: int
    remaining_seconds: int | None
    overtime_seconds: int | None
    interruptions: list[FocusInterruptionRead]
    created_at: datetime
    updated_at: datetime
