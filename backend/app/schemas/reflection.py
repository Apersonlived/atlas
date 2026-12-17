"""Daily reflection and weekly summary schemas."""

from datetime import date, datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.models.enums import FocusInterruptionCategory


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class ReflectionUpsert(BaseModel):
    """Full reflection payload for a date; blank fields are stored as null."""

    completed_work: str | None = Field(default=None, max_length=5000)
    blockers: str | None = Field(default=None, max_length=5000)
    distractions: str | None = Field(default=None, max_length=5000)
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("completed_work", "blockers", "distractions", "notes")
    @classmethod
    def validate_text(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @model_validator(mode="after")
    def require_some_content(self) -> "ReflectionUpsert":
        if not any(
            (
                self.completed_work,
                self.blockers,
                self.distractions,
                self.notes,
            )
        ):
            raise ValueError("Add at least one reflection note.")
        return self


class ReflectionRead(BaseModel):
    """A daily reflection owned by the current account."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    reflection_date: date
    completed_work: str | None
    blockers: str | None
    distractions: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class InterruptionBreakdown(BaseModel):
    """Interruption counts by category; `break` is a reserved word."""

    model_config = ConfigDict(populate_by_name=True)

    internal: int = 0
    external: int = 0
    break_: int = Field(default=0, alias="break")
    other: int = 0


class WeeklyFocusSummary(BaseModel):
    """Focus totals for the week."""

    completed_sessions: int
    abandoned_sessions: int
    planned_minutes: int
    actual_minutes: int
    interruptions_total: int
    interruptions_by_category: InterruptionBreakdown


class WeeklyTaskSummary(BaseModel):
    """Task and plan totals for the week."""

    tasks_completed: int
    days_planned: int
    rest_days: int
    planned_items: int
    unfinished_items: int
    mits_planned: int
    mits_kept: int


class TaskTimeSummary(BaseModel):
    """Completed focus time for one task snapshot during the week."""

    task_id: int | None
    task_title: str
    session_count: int
    planned_minutes: int
    actual_minutes: int
    interruption_count: int


class RecurringItem(BaseModel):
    """An obstacle line that appeared on more than one reflection day."""

    text: str
    count: int


class RecurringObstacles(BaseModel):
    """Recurring blockers and distractions for the week."""

    blockers: list[RecurringItem]
    distractions: list[RecurringItem]


class WeeklySummaryRead(BaseModel):
    """Deterministic weekly progress summary and recurring obstacles."""

    week_start: date
    week_end: date
    focus: WeeklyFocusSummary
    tasks: WeeklyTaskSummary
    reflections_count: int
    recurring_obstacles: RecurringObstacles
    task_time: list[TaskTimeSummary]
    insights: list[str]
