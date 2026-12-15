"""Daily planning, snapshots, workload, and carry-forward."""

from datetime import date, timedelta

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import DailyPlan, DailyPlanItem, Project, Task
from app.models.enums import TaskStatus
from app.schemas.plan import (
    CarryForwardItem,
    PlanItemRead,
    PlanRead,
    PlanSummary,
    PlanUpsert,
)
from app.services import settings as settings_service
from app.services import tasks as task_service


class PastPlanError(Exception):
    """Raised when a request tries to modify a past plan."""


class UnknownPlanTaskError(Exception):
    """Raised when a plan references a task the account does not own."""

    def __init__(self, task_id: int) -> None:
        super().__init__(f"Task {task_id} was not found for this account.")
        self.task_id = task_id


class NothingToCarryForwardError(Exception):
    """Raised when an earlier plan has no unfinished items to move."""


def _today() -> date:
    return date.today()


async def get_plan(
    session: AsyncSession, user_id: int, plan_date: date
) -> DailyPlan | None:
    """Return one plan with its items, or None when no plan exists."""

    statement = (
        select(DailyPlan)
        .options(selectinload(DailyPlan.items))
        .where(DailyPlan.user_id == user_id, DailyPlan.plan_date == plan_date)
        .execution_options(populate_existing=True)
    )
    return await session.scalar(statement)


async def list_plans(
    session: AsyncSession,
    user_id: int,
    *,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int | None = None,
) -> list[DailyPlan]:
    """Return plans ordered newest first, with items loaded."""

    statement = (
        select(DailyPlan)
        .options(selectinload(DailyPlan.items))
        .where(DailyPlan.user_id == user_id)
        .order_by(DailyPlan.plan_date.desc())
        .execution_options(populate_existing=True)
    )
    if from_date is not None:
        statement = statement.where(DailyPlan.plan_date >= from_date)
    if to_date is not None:
        statement = statement.where(DailyPlan.plan_date <= to_date)
    if limit is not None:
        statement = statement.limit(limit)
    return list((await session.scalars(statement)).all())


async def _owned_tasks(
    session: AsyncSession, user_id: int, task_ids: list[int]
) -> dict[int, Task]:
    if not task_ids:
        return {}
    rows = (
        await session.scalars(
            select(Task).where(Task.user_id == user_id, Task.id.in_(task_ids))
        )
    ).all()
    return {task.id: task for task in rows}


async def _effective_estimates(
    session: AsyncSession, user_id: int, task_ids: list[int]
) -> dict[int, int | None]:
    tasks = await _owned_tasks(session, user_id, task_ids)
    stats = await task_service.subtask_stats(session, user_id, task_ids)
    result: dict[int, int | None] = {}
    for task_id, task in tasks.items():
        total, _, estimate_sum = stats.get(task_id, (0, 0, None))
        result[task_id] = estimate_sum if total > 0 else task.estimated_minutes
    return result


async def upsert_plan(
    session: AsyncSession,
    user_id: int,
    plan_date: date,
    payload: PlanUpsert,
    *,
    today: date | None = None,
) -> DailyPlan:
    """Create or replace a day's plan with fresh title/minute snapshots."""

    current_day = today or _today()
    if plan_date < current_day:
        raise PastPlanError

    task_ids = [item.task_id for item in payload.items]
    tasks = await _owned_tasks(session, user_id, task_ids)
    for task_id in task_ids:
        if task_id not in tasks:
            raise UnknownPlanTaskError(task_id)
    estimates = await _effective_estimates(session, user_id, task_ids)

    plan = await get_plan(session, user_id, plan_date)
    if plan is None:
        plan = DailyPlan(user_id=user_id, plan_date=plan_date)
        session.add(plan)
        await session.flush()
    else:
        await session.execute(
            delete(DailyPlanItem).where(DailyPlanItem.plan_id == plan.id)
        )

    plan.is_rest_day = payload.is_rest_day

    for index, item in enumerate(payload.items):
        task = tasks[item.task_id]
        planned = item.planned_minutes
        if planned is None:
            planned = estimates.get(item.task_id)
        session.add(
            DailyPlanItem(
                user_id=user_id,
                plan_id=plan.id,
                task_id=task.id,
                task_title=task.title,
                planned_minutes=planned,
                is_mit=item.is_mit,
                sort_order=index,
            )
        )

    await session.commit()
    refreshed = await get_plan(session, user_id, plan_date)
    assert refreshed is not None
    return refreshed


async def _plan_item_task_context(
    session: AsyncSession, user_id: int, task_ids: list[int]
) -> dict[int, tuple[TaskStatus, int | None, str | None]]:
    ids = [task_id for task_id in task_ids if task_id is not None]
    if not ids:
        return {}
    rows = (
        await session.execute(
            select(Task.id, Task.status, Task.project_id, Project.title)
            .outerjoin(Project, Task.project_id == Project.id)
            .where(Task.user_id == user_id, Task.id.in_(ids))
        )
    ).all()
    return {
        task_id: (status, project_id, project_title)
        for task_id, status, project_id, project_title in rows
    }


async def serialize_plan(
    session: AsyncSession,
    user_id: int,
    plan: DailyPlan,
    *,
    capacity_minutes: int | None = None,
) -> PlanRead:
    """Build the API representation including workload and task context."""

    if capacity_minutes is None:
        settings = await settings_service.get_commitment_settings(
            session, user_id
        )
        capacity_minutes = settings.daily_capacity_minutes

    context = await _plan_item_task_context(
        session, user_id, [item.task_id for item in plan.items]
    )
    ordered_items = sorted(plan.items, key=lambda item: (item.sort_order, item.id))
    items: list[PlanItemRead] = []
    for item in ordered_items:
        task_status, project_id, project_title = (
            context.get(item.task_id, (None, None, None))
            if item.task_id is not None
            else (None, None, None)
        )
        items.append(
            PlanItemRead(
                id=item.id,
                task_id=item.task_id,
                task_title=item.task_title,
                planned_minutes=item.planned_minutes,
                is_mit=item.is_mit,
                sort_order=item.sort_order,
                task_status=task_status,
                project_id=project_id,
                project_title=project_title,
            )
        )

    planned_minutes = sum(item.planned_minutes or 0 for item in ordered_items)
    mit_item = next((item for item in ordered_items if item.is_mit), None)
    return PlanRead(
        id=plan.id,
        plan_date=plan.plan_date,
        is_rest_day=plan.is_rest_day,
        items=items,
        mit_item_id=mit_item.id if mit_item else None,
        task_count=len(ordered_items),
        planned_minutes=planned_minutes,
        capacity_minutes=capacity_minutes,
        over_capacity=planned_minutes > capacity_minutes,
        read_only=plan.plan_date < _today(),
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


async def serialize_summary(
    session: AsyncSession,
    user_id: int,
    plan: DailyPlan,
    *,
    outcome_state: str | None = None,
) -> PlanSummary:
    """Build a compact plan row for history lists."""

    context = await _plan_item_task_context(
        session, user_id, [item.task_id for item in plan.items]
    )
    ordered_items = sorted(plan.items, key=lambda item: (item.sort_order, item.id))
    mit_item = next((item for item in ordered_items if item.is_mit), None)
    mit_completed = False
    if mit_item is not None and mit_item.task_id is not None:
        task_status = context.get(mit_item.task_id, (None, None, None))[0]
        mit_completed = task_status == TaskStatus.COMPLETED

    return PlanSummary(
        plan_date=plan.plan_date,
        is_rest_day=plan.is_rest_day,
        task_count=len(ordered_items),
        planned_minutes=sum(item.planned_minutes or 0 for item in ordered_items),
        mit_title=mit_item.task_title if mit_item else None,
        mit_completed=mit_completed,
        outcome_state=outcome_state,
    )


async def _source_plan_for_carry_forward(
    session: AsyncSession,
    user_id: int,
    target_date: date,
    from_date: date | None,
) -> DailyPlan | None:
    if from_date is not None:
        return await get_plan(session, user_id, from_date)

    window_start = target_date - timedelta(days=14)
    statement = (
        select(DailyPlan)
        .options(selectinload(DailyPlan.items))
        .where(
            DailyPlan.user_id == user_id,
            DailyPlan.plan_date < target_date,
            DailyPlan.plan_date >= window_start,
        )
        .order_by(DailyPlan.plan_date.desc())
        .limit(1)
        .execution_options(populate_existing=True)
    )
    return await session.scalar(statement)


async def carry_forward_candidates(
    session: AsyncSession,
    user_id: int,
    target_date: date,
    *,
    from_date: date | None = None,
) -> list[CarryForwardItem]:
    """Return unfinished task items from the most recent earlier plan."""

    source = await _source_plan_for_carry_forward(
        session, user_id, target_date, from_date
    )
    if source is None or source.is_rest_day:
        return []

    target = await get_plan(session, user_id, target_date)
    existing_task_ids = {
        item.task_id for item in (target.items if target else []) if item.task_id
    }

    task_ids = [
        item.task_id
        for item in source.items
        if item.task_id is not None and item.task_id not in existing_task_ids
    ]
    tasks = await _owned_tasks(session, user_id, task_ids)

    candidates: list[CarryForwardItem] = []
    for item in sorted(source.items, key=lambda entry: (entry.sort_order, entry.id)):
        if item.task_id is None or item.task_id in existing_task_ids:
            continue
        task = tasks.get(item.task_id)
        if task is None or task.status == TaskStatus.COMPLETED:
            continue
        candidates.append(
            CarryForwardItem(
                task_id=item.task_id,
                task_title=item.task_title,
                planned_minutes=item.planned_minutes,
                source_date=source.plan_date,
            )
        )
    return candidates


async def carry_forward(
    session: AsyncSession,
    user_id: int,
    target_date: date,
    *,
    from_date: date | None = None,
    today: date | None = None,
) -> DailyPlan:
    """Copy unfinished items into a new date's plan without touching history."""

    current_day = today or _today()
    if target_date < current_day:
        raise PastPlanError

    candidates = await carry_forward_candidates(
        session, user_id, target_date, from_date=from_date
    )
    if not candidates:
        raise NothingToCarryForwardError

    target = await get_plan(session, user_id, target_date)
    if target is None:
        target = DailyPlan(user_id=user_id, plan_date=target_date)
        session.add(target)
        await session.flush()
        next_order = 0
        existing_task_ids: set[int] = set()
    else:
        next_order = (
            max((item.sort_order for item in target.items), default=-1) + 1
        )
        existing_task_ids = {
            item.task_id for item in target.items if item.task_id
        }

    for index, candidate in enumerate(candidates):
        if candidate.task_id in existing_task_ids:
            continue
        session.add(
            DailyPlanItem(
                user_id=user_id,
                plan_id=target.id,
                task_id=candidate.task_id,
                task_title=candidate.task_title,
                planned_minutes=candidate.planned_minutes,
                is_mit=False,
                sort_order=next_order + index,
            )
        )

    await session.commit()
    refreshed = await get_plan(session, user_id, target_date)
    assert refreshed is not None
    return refreshed
