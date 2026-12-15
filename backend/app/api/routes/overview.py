"""Overview and momentum routes."""

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import CurrentSession, CurrentUser
from app.schemas.plan import MomentumRead, OverviewRead
from app.services import momentum as momentum_service
from app.services import overview as overview_service

router = APIRouter(tags=["overview"])


@router.get("/overview", response_model=OverviewRead)
async def get_overview(
    session: CurrentSession,
    current_user: CurrentUser,
    period_days: int = Query(default=7),
) -> OverviewRead:
    """Return the summary behind the Today / Overview switch."""

    if period_days not in (7, 30, 90):
        raise HTTPException(
            status_code=422,
            detail="period_days must be 7, 30, or 90.",
        )
    return await overview_service.build_overview(
        session, current_user.id, period_days=period_days
    )


@router.get("/momentum", response_model=MomentumRead)
async def get_momentum(
    session: CurrentSession,
    current_user: CurrentUser,
    days: int = Query(default=14, ge=7, le=30),
) -> MomentumRead:
    """Return the account's private momentum status."""

    return await momentum_service.momentum_summary(
        session, current_user.id, days=days
    )
