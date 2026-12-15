"""Momentum, freeze tokens, and the private streak.

Momentum is derived, never a stored score. `DailyOutcome` rows are recomputed
from plans and task completion so history stays honest when a task is reopened
or a plan is edited. The recomputation is intentionally small: personal plans
are a handful of rows per day.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DailyOutcome, DailyPlan, DailyPlanItem, Task
from app.models.enums import DailyOutcomeState, TaskStatus
from app.schemas.plan import MomentumDay, MomentumRead
from app.services import plans as plan_service
from app.services import settings as settings_service

FREEZE_BANK_CAP = 3
TASKS_PER_FREEZE = 5
KEPT_STATES = {
    DailyOutcomeState.KEPT,
    DailyOutcomeState.REST,
    DailyOutcomeState.FREEZE,
}


@dataclass(frozen=True)
class OutcomeSnapshot:
    state: DailyOutcomeState
    freezes_earned: int = 0
    freezes_used: int = 0


def _today() -> date:
    return date.today()


async def _task_statuses(
    session: AsyncSession, user_id: int, task_ids: list[int]
) -> dict[int, TaskStatus]:
    ids = [task_id for task_id in task_ids if task_id is not None]
    if not ids:
        return {}
    rows = (
        await session.execute(
            select(Task.id, Task.status).where(
                Task.user_id == user_id, Task.id.in_(ids)
            )
        )
    ).all()
    return {task_id: status for task_id, status in rows}


def _plan_mit(plan: DailyPlan) -> DailyPlanItem | None:
    return next((item for item in plan.items if item.is_mit), None)


async def settle_outcomes(
    session: AsyncSession, user_id: int, *, today: date | None = None
) -> dict[date, OutcomeSnapshot]:
    """Recompute and persist outcomes for every plan up to today."""

    current_day = today or _today()
    plans = await plan_service.list_plans(
        session, user_id, to_date=current_day
    )
    plans = sorted(plans, key=lambda plan: plan.plan_date)

    task_ids = [
        item.task_id
        for plan in plans
        for item in plan.items
        if item.task_id is not None
    ]
    statuses = await _task_statuses(session, user_id, task_ids)

    desired: dict[date, OutcomeSnapshot] = {}
    bank = 0
    completed_total = 0
    awarded_total = 0

    for plan in plans:
        if plan.is_rest_day:
            desired[plan.plan_date] = OutcomeSnapshot(
                state=DailyOutcomeState.REST
            )
            continue

        completed_today = sum(
            1
            for item in plan.items
            if item.task_id is not None
            and statuses.get(item.task_id) == TaskStatus.COMPLETED
        )

        mit = _plan_mit(plan)
        state = DailyOutcomeState.NEUTRAL
        freezes_used = 0

        if mit is not None and mit.task_id is not None:
            mit_status = statuses.get(mit.task_id)
            if mit_status == TaskStatus.COMPLETED:
                state = DailyOutcomeState.KEPT
            elif plan.plan_date < current_day:
                if bank > 0:
                    bank -= 1
                    freezes_used = 1
                    state = DailyOutcomeState.FREEZE
                else:
                    state = DailyOutcomeState.MISSED

        # Award tokens after the day's state so a day cannot rescue itself.
        completed_total += completed_today
        newly_earned = completed_total // TASKS_PER_FREEZE - awarded_total
        freezes_earned = 0
        for _ in range(newly_earned):
            awarded_total += 1
            if bank < FREEZE_BANK_CAP:
                bank += 1
                freezes_earned += 1

        desired[plan.plan_date] = OutcomeSnapshot(
            state=state,
            freezes_earned=freezes_earned,
            freezes_used=freezes_used,
        )

    existing_rows = (
        await session.scalars(
            select(DailyOutcome).where(DailyOutcome.user_id == user_id)
        )
    ).all()
    existing = {row.outcome_date: row for row in existing_rows}

    for outcome_date in set(existing) - set(desired):
        await session.delete(existing[outcome_date])

    for outcome_date, snapshot in desired.items():
        row = existing.get(outcome_date)
        if row is None:
            session.add(
                DailyOutcome(
                    user_id=user_id,
                    outcome_date=outcome_date,
                    state=snapshot.state,
                    freezes_earned=snapshot.freezes_earned,
                    freezes_used=snapshot.freezes_used,
                )
            )
        else:
            row.state = snapshot.state
            row.freezes_earned = snapshot.freezes_earned
            row.freezes_used = snapshot.freezes_used

    await session.commit()
    return desired


def _today_state(plan: DailyPlan | None, statuses: dict[int, TaskStatus]) -> str:
    if plan is None:
        return "no_plan"
    if plan.is_rest_day:
        return "rest"
    mit = _plan_mit(plan)
    if mit is None or mit.task_id is None:
        return "no_mit"
    if statuses.get(mit.task_id) == TaskStatus.COMPLETED:
        return "kept"
    return "in_progress"


def _streak(
    outcomes: dict[date, OutcomeSnapshot], today_state: str, current_day: date
) -> int:
    streak = 0
    cursor = current_day - timedelta(days=1)
    while True:
        outcome = outcomes.get(cursor)
        if outcome is None or outcome.state not in KEPT_STATES:
            break
        streak += 1
        cursor -= timedelta(days=1)

    if today_state in {"kept", "rest"}:
        streak += 1
    return streak


async def momentum_summary(
    session: AsyncSession,
    user_id: int,
    *,
    days: int = 14,
    today: date | None = None,
) -> MomentumRead:
    """Return the private streak, freeze bank, and recent day dots."""

    current_day = today or _today()
    settings = await settings_service.get_commitment_settings(session, user_id)

    plans = await plan_service.list_plans(
        session, user_id, to_date=current_day
    )
    plans_by_date = {plan.plan_date: plan for plan in plans}
    task_ids = [
        item.task_id
        for plan in plans
        for item in plan.items
        if item.task_id is not None
    ]
    statuses = await _task_statuses(session, user_id, task_ids)

    outcomes = await settle_outcomes(session, user_id, today=current_day)
    bank = max(
        0,
        min(
            FREEZE_BANK_CAP,
            sum(item.freezes_earned for item in outcomes.values())
            - sum(item.freezes_used for item in outcomes.values()),
        ),
    )

    today_state = _today_state(plans_by_date.get(current_day), statuses)
    streak = _streak(outcomes, today_state, current_day)

    dots: list[MomentumDay] = []
    for offset in range(days - 1, -1, -1):
        day = current_day - timedelta(days=offset)
        if day == current_day:
            state = today_state
        else:
            outcome = outcomes.get(day)
            state = outcome.state.value if outcome else "none"
        dots.append(MomentumDay(day=day, state=state))

    return MomentumRead(
        enabled=settings.momentum_enabled,
        streak=streak if settings.momentum_enabled else 0,
        freeze_bank=bank if settings.momentum_enabled else 0,
        today_state=today_state,
        days=dots,
    )
