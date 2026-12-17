"""Task request and response schemas."""

from datetime import date, datetime, timezone
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.models.enums import Priority, TaskStatus
from app.schemas.validators import clean_title

TaskSort = Literal["created", "due_date", "priority"]


def _normalize_reminder_at(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Reminder time must include a time zone.")
    return value.astimezone(timezone.utc)


class TaskCreate(BaseModel):
    """Payload for `POST /tasks`."""

    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus = TaskStatus.TODO
    priority: Priority = Priority.MEDIUM
    due_date: date | None = None
    estimated_minutes: int | None = Field(default=None, gt=0)
    project_id: int | None = None
    parent_task_id: int | None = None
    reminder_enabled: bool = False
    reminder_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return clean_title(value)

    @field_validator("reminder_at")
    @classmethod
    def validate_reminder_at(cls, value: datetime | None) -> datetime | None:
        return _normalize_reminder_at(value)

    @model_validator(mode="after")
    def validate_reminder(self) -> "TaskCreate":
        if self.reminder_enabled and self.reminder_at is None:
            raise ValueError("Set a reminder time or turn the reminder off.")
        return self


class TaskUpdate(BaseModel):
    """Payload for `PATCH /tasks/{task_id}`.

    Omitted fields are left unchanged. Explicit `null` clears nullable fields.
    """

    title: str | None = Field(default=None, max_length=200)
    description: str | None = None
    status: TaskStatus | None = None
    priority: Priority | None = None
    due_date: date | None = None
    estimated_minutes: int | None = Field(default=None, gt=0)
    project_id: int | None = None
    parent_task_id: int | None = None
    reminder_enabled: bool | None = None
    reminder_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Title cannot be null.")
        return clean_title(value)

    @field_validator("status", "priority", "reminder_enabled")
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("This field cannot be null.")
        return value

    @field_validator("reminder_at")
    @classmethod
    def validate_reminder_at(cls, value: datetime | None) -> datetime | None:
        return _normalize_reminder_at(value)


class TaskRead(BaseModel):
    """Task representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: Priority
    project_id: int | None
    parent_task_id: int | None
    due_date: date | None
    estimated_minutes: int | None
    # When a task has subtasks, its planning estimate is the sum of theirs.
    effective_estimated_minutes: int | None = None
    subtask_count: int = 0
    completed_subtask_count: int = 0
    completed_at: datetime | None
    reminder_enabled: bool
    reminder_at: datetime | None
    created_at: datetime
    updated_at: datetime
