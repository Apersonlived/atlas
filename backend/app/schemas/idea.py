"""Idea Inbox request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import IdeaStatus, Priority, ProjectStatus
from app.schemas.validators import clean_title


def _clean_note(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class IdeaCreate(BaseModel):
    """Payload for `POST /api/ideas`."""

    title: str = Field(min_length=1, max_length=200)
    note: str | None = Field(default=None, max_length=5000)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return clean_title(value)

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: str | None) -> str | None:
        return _clean_note(value)


class PromoteIdeaRequest(BaseModel):
    """Optional project choices when promoting an idea."""

    status: ProjectStatus = ProjectStatus.PLANNED
    priority: Priority = Priority.MEDIUM


class IdeaRead(BaseModel):
    """An Idea Inbox entry owned by the current account."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    note: str | None
    status: IdeaStatus
    project_id: int | None
    created_at: datetime
    updated_at: datetime
