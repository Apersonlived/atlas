"""Deterministic export of one account's data."""

import csv
import io
from datetime import date, datetime, timezone
from enum import Enum
from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    CommitmentSettings,
    DailyOutcome,
    DailyPlan,
    DailyPlanItem,
    FocusInterruption,
    FocusSession,
    Idea,
    Project,
    Reflection,
    Task,
    User,
)
from app.services.settings import (
    DEFAULT_ACTIVE_PROJECT_LIMIT,
    DEFAULT_DAILY_CAPACITY_MINUTES,
)

SCHEMA_VERSION = "1.1"

ExportEntity = Literal[
    "projects",
    "tasks",
    "ideas",
    "daily-plans",
    "daily-plan-items",
    "daily-outcomes",
    "focus-sessions",
    "focus-interruptions",
    "reflections",
]

CSV_HEADERS: dict[str, tuple[str, ...]] = {
    "projects": (
        "id",
        "title",
        "description",
        "status",
        "priority",
        "start_date",
        "target_date",
        "created_at",
        "updated_at",
    ),
    "tasks": (
        "id",
        "project_id",
        "parent_task_id",
        "title",
        "description",
        "status",
        "priority",
        "due_date",
        "estimated_minutes",
        "completed_at",
        "created_at",
        "updated_at",
    ),
    "ideas": (
        "id",
        "project_id",
        "title",
        "note",
        "status",
        "created_at",
        "updated_at",
    ),
    "daily-plans": (
        "id",
        "plan_date",
        "is_rest_day",
        "created_at",
        "updated_at",
    ),
    "daily-plan-items": (
        "id",
        "plan_id",
        "task_id",
        "task_title",
        "planned_minutes",
        "is_mit",
        "sort_order",
        "created_at",
        "updated_at",
    ),
    "daily-outcomes": (
        "id",
        "outcome_date",
        "state",
        "freezes_earned",
        "freezes_used",
        "created_at",
        "updated_at",
    ),
    "focus-sessions": (
        "id",
        "task_id",
        "task_title",
        "planned_minutes",
        "status",
        "started_at",
        "ended_at",
        "paused_at",
        "paused_seconds",
        "actual_seconds",
        "closing_note",
        "created_at",
        "updated_at",
    ),
    "focus-interruptions": (
        "id",
        "session_id",
        "category",
        "note",
        "created_at",
        "updated_at",
    ),
    "reflections": (
        "id",
        "reflection_date",
        "completed_work",
        "blockers",
        "distractions",
        "notes",
        "created_at",
        "updated_at",
    ),
}


def _isoformat(value: datetime | date) -> str:
    return value.isoformat()


def _project_row(project: Project) -> dict[str, Any]:
    return {
        "id": project.id,
        "title": project.title,
        "description": project.description,
        "status": project.status.value,
        "priority": project.priority.value,
        "start_date": project.start_date.isoformat()
        if project.start_date
        else None,
        "target_date": project.target_date.isoformat()
        if project.target_date
        else None,
        "created_at": _isoformat(project.created_at),
        "updated_at": _isoformat(project.updated_at),
    }


def _task_row(task: Task) -> dict[str, Any]:
    return {
        "id": task.id,
        "project_id": task.project_id,
        "parent_task_id": task.parent_task_id,
        "title": task.title,
        "description": task.description,
        "status": task.status.value,
        "priority": task.priority.value,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "estimated_minutes": task.estimated_minutes,
        "completed_at": _isoformat(task.completed_at)
        if task.completed_at
        else None,
        "created_at": _isoformat(task.created_at),
        "updated_at": _isoformat(task.updated_at),
    }


def _idea_row(idea: Idea) -> dict[str, Any]:
    return {
        "id": idea.id,
        "project_id": idea.project_id,
        "title": idea.title,
        "note": idea.note,
        "status": idea.status.value,
        "created_at": _isoformat(idea.created_at),
        "updated_at": _isoformat(idea.updated_at),
    }


def _plan_row(plan: DailyPlan) -> dict[str, Any]:
    return {
        "id": plan.id,
        "plan_date": plan.plan_date.isoformat(),
        "is_rest_day": plan.is_rest_day,
        "created_at": _isoformat(plan.created_at),
        "updated_at": _isoformat(plan.updated_at),
    }


def _plan_item_row(item: DailyPlanItem) -> dict[str, Any]:
    return {
        "id": item.id,
        "plan_id": item.plan_id,
        "task_id": item.task_id,
        "task_title": item.task_title,
        "planned_minutes": item.planned_minutes,
        "is_mit": item.is_mit,
        "sort_order": item.sort_order,
        "created_at": _isoformat(item.created_at),
        "updated_at": _isoformat(item.updated_at),
    }


def _outcome_row(outcome: DailyOutcome) -> dict[str, Any]:
    return {
        "id": outcome.id,
        "outcome_date": outcome.outcome_date.isoformat(),
        "state": outcome.state.value,
        "freezes_earned": outcome.freezes_earned,
        "freezes_used": outcome.freezes_used,
        "created_at": _isoformat(outcome.created_at),
        "updated_at": _isoformat(outcome.updated_at),
    }


def _focus_session_row(focus: FocusSession) -> dict[str, Any]:
    return {
        "id": focus.id,
        "task_id": focus.task_id,
        "task_title": focus.task_title,
        "planned_minutes": focus.planned_minutes,
        "status": focus.status.value,
        "started_at": _isoformat(focus.started_at),
        "ended_at": _isoformat(focus.ended_at) if focus.ended_at else None,
        "paused_at": _isoformat(focus.paused_at) if focus.paused_at else None,
        "paused_seconds": focus.paused_seconds,
        "actual_seconds": focus.actual_seconds,
        "closing_note": focus.closing_note,
        "created_at": _isoformat(focus.created_at),
        "updated_at": _isoformat(focus.updated_at),
    }


def _focus_interruption_row(
    interruption: FocusInterruption,
) -> dict[str, Any]:
    return {
        "id": interruption.id,
        "session_id": interruption.session_id,
        "category": interruption.category.value,
        "note": interruption.note,
        "created_at": _isoformat(interruption.created_at),
        "updated_at": _isoformat(interruption.updated_at),
    }


def _reflection_row(reflection: Reflection) -> dict[str, Any]:
    return {
        "id": reflection.id,
        "reflection_date": reflection.reflection_date.isoformat(),
        "completed_work": reflection.completed_work,
        "blockers": reflection.blockers,
        "distractions": reflection.distractions,
        "notes": reflection.notes,
        "created_at": _isoformat(reflection.created_at),
        "updated_at": _isoformat(reflection.updated_at),
    }


async def _settings_row(
    session: AsyncSession, user_id: int
) -> dict[str, Any]:
    settings = await session.scalar(
        select(CommitmentSettings).where(CommitmentSettings.user_id == user_id)
    )
    if settings is None:
        return {
            "active_project_limit": DEFAULT_ACTIVE_PROJECT_LIMIT,
            "daily_capacity_minutes": DEFAULT_DAILY_CAPACITY_MINUTES,
            "momentum_enabled": False,
            "created_at": None,
            "updated_at": None,
        }
    return {
        "active_project_limit": settings.active_project_limit,
        "daily_capacity_minutes": settings.daily_capacity_minutes,
        "momentum_enabled": settings.momentum_enabled,
        "created_at": _isoformat(settings.created_at),
        "updated_at": _isoformat(settings.updated_at),
    }


async def build_json_bundle(
    session: AsyncSession, user: User
) -> dict[str, Any]:
    """Return every row owned by the account, ordered deterministically."""

    projects = list(
        (
            await session.scalars(
                select(Project)
                .where(Project.user_id == user.id)
                .order_by(Project.id)
            )
        ).all()
    )
    tasks = list(
        (
            await session.scalars(
                select(Task)
                .where(Task.user_id == user.id)
                .order_by(Task.id)
            )
        ).all()
    )
    ideas = list(
        (
            await session.scalars(
                select(Idea)
                .where(Idea.user_id == user.id)
                .order_by(Idea.id)
            )
        ).all()
    )
    plans = list(
        (
            await session.scalars(
                select(DailyPlan)
                .where(DailyPlan.user_id == user.id)
                .order_by(DailyPlan.plan_date, DailyPlan.id)
            )
        ).all()
    )
    items = list(
        (
            await session.scalars(
                select(DailyPlanItem)
                .where(DailyPlanItem.user_id == user.id)
                .order_by(
                    DailyPlanItem.plan_id,
                    DailyPlanItem.sort_order,
                    DailyPlanItem.id,
                )
            )
        ).all()
    )
    outcomes = list(
        (
            await session.scalars(
                select(DailyOutcome)
                .where(DailyOutcome.user_id == user.id)
                .order_by(DailyOutcome.outcome_date, DailyOutcome.id)
            )
        ).all()
    )
    focus_sessions = list(
        (
            await session.scalars(
                select(FocusSession)
                .where(FocusSession.user_id == user.id)
                .order_by(FocusSession.started_at, FocusSession.id)
            )
        ).all()
    )
    interruptions = list(
        (
            await session.scalars(
                select(FocusInterruption)
                .where(FocusInterruption.user_id == user.id)
                .order_by(
                    FocusInterruption.session_id,
                    FocusInterruption.created_at,
                    FocusInterruption.id,
                )
            )
        ).all()
    )
    reflections = list(
        (
            await session.scalars(
                select(Reflection)
                .where(Reflection.user_id == user.id)
                .order_by(Reflection.reflection_date, Reflection.id)
            )
        ).all()
    )

    items_by_plan: dict[int, list[dict[str, Any]]] = {}
    for item in items:
        items_by_plan.setdefault(item.plan_id, []).append(_plan_item_row(item))

    interruptions_by_session: dict[int, list[dict[str, Any]]] = {}
    for interruption in interruptions:
        interruptions_by_session.setdefault(
            interruption.session_id, []
        ).append(_focus_interruption_row(interruption))

    return {
        "schema_version": SCHEMA_VERSION,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "account": {
            "email": user.email,
            "created_at": _isoformat(user.created_at),
            "updated_at": _isoformat(user.updated_at),
        },
        "commitment_settings": await _settings_row(session, user.id),
        "projects": [_project_row(project) for project in projects],
        "tasks": [_task_row(task) for task in tasks],
        "ideas": [_idea_row(idea) for idea in ideas],
        "daily_plans": [
            {**_plan_row(plan), "items": items_by_plan.get(plan.id, [])}
            for plan in plans
        ],
        "daily_outcomes": [_outcome_row(outcome) for outcome in outcomes],
        "focus_sessions": [
            {
                **_focus_session_row(focus),
                "interruptions": interruptions_by_session.get(focus.id, []),
            }
            for focus in focus_sessions
        ],
        "reflections": [_reflection_row(row) for row in reflections],
    }


async def _entity_rows(
    session: AsyncSession, user_id: int, entity: ExportEntity
) -> list[dict[str, Any]]:
    if entity == "projects":
        rows = await session.scalars(
            select(Project).where(Project.user_id == user_id).order_by(Project.id)
        )
        return [_project_row(project) for project in rows.all()]

    if entity == "tasks":
        rows = await session.scalars(
            select(Task).where(Task.user_id == user_id).order_by(Task.id)
        )
        return [_task_row(task) for task in rows.all()]

    if entity == "ideas":
        rows = await session.scalars(
            select(Idea).where(Idea.user_id == user_id).order_by(Idea.id)
        )
        return [_idea_row(idea) for idea in rows.all()]

    if entity == "daily-plans":
        rows = await session.scalars(
            select(DailyPlan)
            .where(DailyPlan.user_id == user_id)
            .order_by(DailyPlan.plan_date, DailyPlan.id)
        )
        return [_plan_row(plan) for plan in rows.all()]

    if entity == "daily-plan-items":
        rows = await session.scalars(
            select(DailyPlanItem)
            .where(DailyPlanItem.user_id == user_id)
            .order_by(
                DailyPlanItem.plan_id,
                DailyPlanItem.sort_order,
                DailyPlanItem.id,
            )
        )
        return [_plan_item_row(item) for item in rows.all()]

    if entity == "daily-outcomes":
        rows = await session.scalars(
            select(DailyOutcome)
            .where(DailyOutcome.user_id == user_id)
            .order_by(DailyOutcome.outcome_date, DailyOutcome.id)
        )
        return [_outcome_row(outcome) for outcome in rows.all()]

    if entity == "focus-sessions":
        rows = await session.scalars(
            select(FocusSession)
            .where(FocusSession.user_id == user_id)
            .order_by(FocusSession.started_at, FocusSession.id)
        )
        return [_focus_session_row(focus) for focus in rows.all()]

    if entity == "focus-interruptions":
        rows = await session.scalars(
            select(FocusInterruption)
            .where(FocusInterruption.user_id == user_id)
            .order_by(
                FocusInterruption.session_id,
                FocusInterruption.created_at,
                FocusInterruption.id,
            )
        )
        return [
            _focus_interruption_row(interruption)
            for interruption in rows.all()
        ]

    rows = await session.scalars(
        select(Reflection)
        .where(Reflection.user_id == user_id)
        .order_by(Reflection.reflection_date, Reflection.id)
    )
    return [_reflection_row(row) for row in rows.all()]


def _csv_cell(value: Any) -> str | int:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Enum):
        return str(value.value)
    if isinstance(value, (datetime, date)):
        return _isoformat(value)
    return value


def rows_to_csv(entity: ExportEntity, rows: list[dict[str, Any]]) -> str:
    """Render rows as CSV with a stable header order and LF newlines."""

    headers = CSV_HEADERS[entity]
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow([_csv_cell(row.get(header)) for header in headers])
    return buffer.getvalue()


async def build_csv(
    session: AsyncSession, user_id: int, entity: ExportEntity
) -> str:
    """Return one entity as CSV, scoped to the account."""

    return rows_to_csv(entity, await _entity_rows(session, user_id, entity))
