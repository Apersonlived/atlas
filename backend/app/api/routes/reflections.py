"""Daily reflection and weekly summary routes."""

from datetime import date

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.api.deps import CurrentSession, CurrentUser
from app.schemas.reflection import (
    ReflectionRead,
    ReflectionUpsert,
    WeeklySummaryRead,
)
from app.services import reflections as reflection_service
from app.services import review as review_service
from app.services.reflections import FutureReflectionError
from app.services.review import FutureWeekError

router = APIRouter(prefix="/reflections", tags=["reflections"])


@router.get("/weekly", response_model=WeeklySummaryRead)
async def get_weekly_summary(
    session: CurrentSession,
    current_user: CurrentUser,
    week_start: date | None = None,
) -> WeeklySummaryRead:
    """Return deterministic progress and obstacles for a seven-day week."""

    try:
        return await review_service.build_weekly_summary(
            session, current_user.id, week_start=week_start
        )
    except FutureWeekError as exc:
        raise HTTPException(
            status_code=422,
            detail="week_start cannot be in the future.",
        ) from exc


@router.get("", response_model=list[ReflectionRead])
async def list_reflections(
    session: CurrentSession,
    current_user: CurrentUser,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = Query(default=90, ge=1, le=366),
) -> list[ReflectionRead]:
    """List the account's daily reflections, newest date first."""

    if from_date is not None and to_date is not None and from_date > to_date:
        raise HTTPException(
            status_code=422, detail="from_date must be on or before to_date."
        )
    rows = await reflection_service.list_reflections(
        session,
        current_user.id,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
    )
    return [ReflectionRead.model_validate(row) for row in rows]


@router.get("/{reflection_date}", response_model=ReflectionRead)
async def get_reflection(
    reflection_date: date,
    session: CurrentSession,
    current_user: CurrentUser,
) -> ReflectionRead:
    """Return one day's reflection, or 404 before it is written."""

    reflection = await reflection_service.get_reflection(
        session, current_user.id, reflection_date
    )
    if reflection is None:
        raise HTTPException(status_code=404, detail="Reflection not found.")
    return ReflectionRead.model_validate(reflection)


@router.put("/{reflection_date}", response_model=ReflectionRead)
async def upsert_reflection(
    reflection_date: date,
    payload: ReflectionUpsert,
    session: CurrentSession,
    current_user: CurrentUser,
) -> ReflectionRead:
    """Create or replace a day's reflection; future dates are rejected."""

    try:
        reflection = await reflection_service.upsert_reflection(
            session, current_user.id, reflection_date, payload
        )
    except FutureReflectionError as exc:
        raise HTTPException(
            status_code=422,
            detail="Reflections cannot be written for a future date.",
        ) from exc
    return ReflectionRead.model_validate(reflection)


@router.delete(
    "/{reflection_date}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_reflection(
    reflection_date: date,
    session: CurrentSession,
    current_user: CurrentUser,
) -> Response:
    """Delete one day's reflection so the day can be cleared."""

    deleted = await reflection_service.delete_reflection(
        session, current_user.id, reflection_date
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Reflection not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
