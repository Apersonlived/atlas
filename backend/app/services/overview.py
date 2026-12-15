"""Overview summary: four plain stats, recent plans, and momentum."""

from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Task
from app.models.enums import DailyOutcomeState, TaskStatus
from app.schemas.plan import (
    FocusByProject,
    OverviewRead,
    OverviewStats,
    PlanSummary,
)
from app.services import momentum as momentum_service
from app.services import plans as plan_service


def _today() -> date:
    return date.today()


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=timezone.utc)


async def build_overview(
    session: AsyncSession,
    user_id: int,
    *,
    period_days: int = 7,
    today: date | None = None,
) -> OverviewRead:
    """Build the summary reached from the Today / Overview switch."""

    current_day = today or _today()
    start_day = current_day - timedelta(days=period_days - 1)

    outcomes = await momentum_service.settle_outcomes(
        session, user_id, today=current_day
    )
    momentum = await momentum_service.momentum_summary(
        session, user_id, days=min(max(period_days, 14), 30), today=current_day
    )

    plans = await plan_service.list_plans(
        session,
        user_id,
        from_date=start_day,
        to_date=current_day,
    )
    plans = sorted(plans, key=lambda plan: plan.plan_date, reverse=True)

    mits_planned = sum(
        1
        for plan in plans
        if not plan.is_rest_day and any(item.is_mit for item in plan.items)
    )
    mits_kept = sum(
        1
        for plan in plans
        if outcomes.get(plan.plan_date, None) is not None
        and outcomes[plan.plan_date].state == DailyOutcomeState.KEPT
    )

    completed_tasks = await session.scalar(
        select(func.count(Task.id)).where(
            Task.user_id == user_id,
            Task.status == TaskStatus.COMPLETED,
            Task.completed_at >= _day_start(start_day),
            Task.completed_at < _day_start(current_day + timedelta(days=1)),
        )
    )

    total_items = 0
    completed_items = 0
    item_task_ids: list[int] = []
    for plan in plans:
        if plan.is_rest_day:
            continue
        total_items += len(plan.items)
        item_task_ids.extend(
            item.task_id for item in plan.items if item.task_id is not None
        )

    if item_task_ids:
        completed_items = int(
            await session.scalar(
                select(func.count(Task.id)).where(
                    Task.user_id == user_id,
                    Task.id.in_(item_task_ids),
                    Task.status == TaskStatus.COMPLETED,
                )
            )
            or 0
        )

    follow_through = (
        round(completed_items / total_items * 100) if total_items else 0
    )

    recent: list[PlanSummary] = []
    for plan in plans[:7]:
        outcome = outcomes.get(plan.plan_date)
        recent.append(
            await plan_service.serialize_summary(
                session,
                user_id,
                plan,
                outcome_state=outcome.state.value if outcome else None,
            )
        )

    # Focus sessions arrive in M4. The shape stays stable so the UI can show a
    # quiet zero instead of inventing a metric.
    focus_by_project: list[FocusByProject] = []

    return OverviewRead(
        period_days=period_days,
        stats=OverviewStats(
            mits_kept=mits_kept,
            mits_planned=mits_planned,
            tasks_completed=int(completed_tasks or 0),
            focus_minutes=0,
            plan_follow_through=follow_through,
        ),
        momentum=momentum,
        recent_plans=recent,
        focus_by_project=focus_by_project,
    )
