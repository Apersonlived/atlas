"""Daily plan, momentum, and overview schemas."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import DailyOutcomeState, TaskStatus


class PlanItemInput(BaseModel):
    """One task chosen for a day's plan."""

    task_id: int = Field(gt=0)
    planned_minutes: int | None = Field(default=None, gt=0)
    is_mit: bool = False


class PlanUpsert(BaseModel):
    """Replace the contents of a plan for a date."""

    items: list[PlanItemInput] = Field(default_factory=list, max_length=50)
    is_rest_day: bool = False

    @model_validator(mode="after")
    def validate_items(self) -> "PlanUpsert":
        task_ids = [item.task_id for item in self.items]
        if len(task_ids) != len(set(task_ids)):
            raise ValueError("A task can appear only once in a plan.")

        mit_count = sum(1 for item in self.items if item.is_mit)
        if mit_count > 1:
            raise ValueError("Choose exactly one most important task.")
        if self.is_rest_day and self.items:
            raise ValueError("A rest day cannot contain plan items.")
        return self


class PlanItemRead(BaseModel):
    """A plan item with the current task context, if the task still exists."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int | None
    task_title: str
    planned_minutes: int | None
    is_mit: bool
    sort_order: int
    task_status: TaskStatus | None = None
    project_id: int | None = None
    project_title: str | None = None


class PlanRead(BaseModel):
    """A day's plan with derived workload."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    plan_date: date
    is_rest_day: bool
    items: list[PlanItemRead]
    mit_item_id: int | None
    task_count: int
    planned_minutes: int
    capacity_minutes: int
    over_capacity: bool
    read_only: bool
    created_at: datetime
    updated_at: datetime


class PlanSummary(BaseModel):
    """Compact plan row for the Overview history list."""

    plan_date: date
    is_rest_day: bool
    task_count: int
    planned_minutes: int
    mit_title: str | None
    mit_completed: bool
    outcome_state: DailyOutcomeState | None = None


class CarryForwardItem(BaseModel):
    """An unfinished item from an earlier plan."""

    task_id: int
    task_title: str
    planned_minutes: int | None
    source_date: date


class MomentumDay(BaseModel):
    """One dot in the private momentum calendar."""

    day: date
    state: str


class MomentumRead(BaseModel):
    """Momentum status for the current account."""

    enabled: bool
    streak: int
    freeze_bank: int
    today_state: str
    days: list[MomentumDay]


class OverviewStats(BaseModel):
    """Four plain numbers, each tied to a decision."""

    mits_kept: int
    mits_planned: int
    tasks_completed: int
    focus_minutes: int
    plan_follow_through: int


class FocusByProject(BaseModel):
    """Focus minutes per project for the small bar list."""

    project_id: int
    project_title: str
    minutes: int


class OverviewRead(BaseModel):
    """The summary half of Today."""

    period_days: int
    stats: OverviewStats
    momentum: MomentumRead
    recent_plans: list[PlanSummary]
    focus_by_project: list[FocusByProject]
