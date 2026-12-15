"""Project request and response schemas."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import Priority, ProjectStatus
from app.schemas.validators import clean_title

ProjectSort = Literal["recent", "target_date", "priority"]


class ProjectBase(BaseModel):
    """Fields shared by create and read schemas."""

    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: ProjectStatus = ProjectStatus.PLANNED
    priority: Priority = Priority.MEDIUM
    start_date: date | None = None
    target_date: date | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return clean_title(value)


class ProjectCreate(ProjectBase):
    """Payload for `POST /projects`."""


class ProjectUpdate(BaseModel):
    """Payload for `PATCH /projects/{project_id}`.

    Omitted fields are left unchanged. Explicit `null` clears nullable fields.
    """

    title: str | None = Field(default=None, max_length=200)
    description: str | None = None
    status: ProjectStatus | None = None
    priority: Priority | None = None
    start_date: date | None = None
    target_date: date | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Title cannot be null.")
        return clean_title(value)

    @field_validator("status", "priority")
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("This field cannot be null.")
        return value


class ProjectRead(ProjectBase):
    """Project representation with derived task progress."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    task_count: int = 0
    completed_task_count: int = 0
    created_at: datetime
    updated_at: datetime


class GuardProject(BaseModel):
    """Minimal active-project row shown by the portfolio guard."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str


class ProjectGuardRead(BaseModel):
    """Whether the account can start another Active project."""

    active_count: int
    limit: int
    at_limit: bool
    active_projects: list[GuardProject]
