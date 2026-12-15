"""Daily plan routes."""

from datetime import date

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import CurrentSession, CurrentUser
from app.schemas.plan import (
    CarryForwardItem,
    PlanRead,
    PlanSummary,
    PlanUpsert,
)
from app.services import momentum as momentum_service
from app.services import plans as plan_service
from app.services.plans import (
    NothingToCarryForwardError,
    PastPlanError,
    UnknownPlanTaskError,
)

router = APIRouter(prefix="/plans", tags=["plans"])


def _past_plan_error() -> HTTPException:
    return HTTPException(
        status_code=409,
        detail="Past plans are history and cannot be changed.",
    )


def _unknown_task_error(error: UnknownPlanTaskError) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail="Task not found for this account.",
    )


@router.get("", response_model=list[PlanSummary])
async def list_plans(
    session: CurrentSession,
    current_user: CurrentUser,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = Query(default=30, ge=1, le=90),
) -> list[PlanSummary]:
    """List plan summaries for history and the Overview page."""

    if from_date is not None and to_date is not None and from_date > to_date:
        raise HTTPException(
            status_code=422, detail="from_date must be on or before to_date."
        )

    plans = await plan_service.list_plans(
        session,
        current_user.id,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
    )
    outcomes = await momentum_service.settle_outcomes(
        session, current_user.id
    )
    summaries: list[PlanSummary] = []
    for plan in plans:
        outcome = outcomes.get(plan.plan_date)
        summaries.append(
            await plan_service.serialize_summary(
                session,
                current_user.id,
                plan,
                outcome_state=outcome.state.value if outcome else None,
            )
        )
    return summaries


@router.get("/{plan_date}", response_model=PlanRead)
async def get_plan(
    plan_date: date,
    session: CurrentSession,
    current_user: CurrentUser,
) -> PlanRead:
    """Return one day's plan, or 404 when it has not been created."""

    plan = await plan_service.get_plan(session, current_user.id, plan_date)
    if plan is None:
        raise HTTPException(status_code=404, detail="No plan for this date.")
    return await plan_service.serialize_plan(session, current_user.id, plan)


@router.put("/{plan_date}", response_model=PlanRead)
async def upsert_plan(
    plan_date: date,
    payload: PlanUpsert,
    session: CurrentSession,
    current_user: CurrentUser,
) -> PlanRead:
    """Create or replace a day's plan."""

    try:
        plan = await plan_service.upsert_plan(
            session, current_user.id, plan_date, payload
        )
    except PastPlanError as exc:
        raise _past_plan_error() from exc
    except UnknownPlanTaskError as exc:
        raise _unknown_task_error(exc) from exc
    return await plan_service.serialize_plan(session, current_user.id, plan)


@router.get(
    "/{plan_date}/carry-forward", response_model=list[CarryForwardItem]
)
async def carry_forward_candidates(
    plan_date: date,
    session: CurrentSession,
    current_user: CurrentUser,
    from_date: date | None = None,
) -> list[CarryForwardItem]:
    """Show unfinished items from the most recent earlier plan."""

    return await plan_service.carry_forward_candidates(
        session, current_user.id, plan_date, from_date=from_date
    )


@router.post("/{plan_date}/carry-forward", response_model=PlanRead)
async def carry_forward(
    plan_date: date,
    session: CurrentSession,
    current_user: CurrentUser,
    from_date: date | None = None,
) -> PlanRead:
    """Copy unfinished items into this date's plan without changing history."""

    try:
        plan = await plan_service.carry_forward(
            session, current_user.id, plan_date, from_date=from_date
        )
    except PastPlanError as exc:
        raise _past_plan_error() from exc
    except NothingToCarryForwardError as exc:
        raise HTTPException(
            status_code=404, detail="Nothing to carry forward."
        ) from exc
    return await plan_service.serialize_plan(session, current_user.id, plan)


@router.get("/{plan_date}/summary", response_model=PlanSummary)
async def get_plan_summary(
    plan_date: date,
    session: CurrentSession,
    current_user: CurrentUser,
) -> PlanSummary:
    """Return a compact row for one date, if a plan exists."""

    plan = await plan_service.get_plan(session, current_user.id, plan_date)
    if plan is None:
        raise HTTPException(status_code=404, detail="No plan for this date.")
    outcomes = await momentum_service.settle_outcomes(
        session, current_user.id
    )
    outcome = outcomes.get(plan.plan_date)
    return await plan_service.serialize_summary(
        session,
        current_user.id,
        plan,
        outcome_state=outcome.state.value if outcome else None,
    )
