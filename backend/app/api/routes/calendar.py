"""Calendar export, preview, feed token, and public feed routes."""

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query, Request, Response, status

from app.api.deps import AppSettings, CurrentSession, CurrentUser
from app.models import CalendarFeed
from app.schemas.calendar import CalendarFeedRead, CalendarUpcomingRead
from app.services import calendar as calendar_service

router = APIRouter(prefix="/calendar", tags=["calendar"])


def _public_base(request: Request, config: AppSettings) -> str:
    configured = config.resolved_public_base_url
    if configured:
        return configured
    return str(request.base_url).rstrip("/")


def _feed_read(
    request: Request, config: AppSettings, feed: CalendarFeed | None
) -> CalendarFeedRead:
    active = bool(feed is not None and feed.token_nonce)
    url = (
        calendar_service.feed_status_url(
            feed,
            config.calendar_feed_secret,
            _public_base(request, config),
        )
        if active
        else None
    )
    return CalendarFeedRead(
        active=active,
        url=url,
        token_created_at=feed.token_created_at if active and feed else None,
    )


@router.get("/upcoming", response_model=CalendarUpcomingRead)
async def get_upcoming(
    session: CurrentSession,
    current_user: CurrentUser,
    days: int = Query(default=7, ge=1, le=31),
    include_due: bool = True,
    include_planned: bool = True,
) -> CalendarUpcomingRead:
    """Return grouped due and planned work for the next days."""

    return await calendar_service.build_upcoming(
        session,
        current_user.id,
        days=days,
        include_due=include_due,
        include_planned=include_planned,
    )


@router.get("/export.ics")
async def export_ics(
    session: CurrentSession,
    current_user: CurrentUser,
    include_due: bool = True,
    include_planned: bool = True,
) -> Response:
    """Download this account's calendar as an ICS file."""

    body = await calendar_service.build_calendar_ics(
        session,
        current_user.id,
        include_due=include_due,
        include_planned=include_planned,
    )
    today = datetime.now(UTC).date().isoformat()
    return Response(
        content=body,
        media_type="text/calendar; charset=utf-8",
        headers={
            "Content-Disposition": (
                f'attachment; filename="atlas-calendar-{today}.ics"'
            ),
            "Cache-Control": "no-store",
            "X-Robots-Tag": "noindex, nofollow",
        },
    )


def _mark_private(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"


@router.get("/feed", response_model=CalendarFeedRead)
async def get_feed_status(
    request: Request,
    response: Response,
    config: AppSettings,
    session: CurrentSession,
    current_user: CurrentUser,
) -> CalendarFeedRead:
    """Return whether the account has an active subscription feed."""

    _mark_private(response)
    feed = await calendar_service.get_feed(session, current_user.id)
    return _feed_read(request, config, feed)


@router.post(
    "/feed",
    response_model=CalendarFeedRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_feed(
    request: Request,
    response: Response,
    config: AppSettings,
    session: CurrentSession,
    current_user: CurrentUser,
) -> CalendarFeedRead:
    """Explicitly activate a calendar subscription URL."""

    _mark_private(response)
    try:
        feed = await calendar_service.create_feed(
            session, current_user.id, config.calendar_feed_secret
        )
    except calendar_service.CalendarNotConfiguredError as exc:
        raise HTTPException(
            status_code=503,
            detail="Calendar feed is not configured.",
        ) from exc
    except calendar_service.FeedAlreadyActiveError as exc:
        raise HTTPException(
            status_code=409,
            detail="Calendar feed is already active.",
        ) from exc
    return _feed_read(request, config, feed)


@router.post("/feed/rotate", response_model=CalendarFeedRead)
async def rotate_feed(
    request: Request,
    response: Response,
    config: AppSettings,
    session: CurrentSession,
    current_user: CurrentUser,
) -> CalendarFeedRead:
    """Replace the active token so the old subscription URL stops working."""

    _mark_private(response)
    try:
        feed = await calendar_service.rotate_feed(
            session, current_user.id, config.calendar_feed_secret
        )
    except calendar_service.CalendarNotConfiguredError as exc:
        raise HTTPException(
            status_code=503,
            detail="Calendar feed is not configured.",
        ) from exc
    except calendar_service.FeedNotActiveError as exc:
        raise HTTPException(
            status_code=409,
            detail="Calendar feed is not active.",
        ) from exc
    return _feed_read(request, config, feed)


@router.delete("/feed", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_feed(
    session: CurrentSession,
    current_user: CurrentUser,
) -> Response:
    """Disable the account's calendar feed token."""

    await calendar_service.revoke_feed(session, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/feed/{token}.ics")
async def public_feed(
    token: str,
    config: AppSettings,
    session: CurrentSession,
    include_due: bool = True,
    include_planned: bool = True,
) -> Response:
    """Serve a tokenized ICS feed without a session cookie."""

    feed = await calendar_service.validate_feed_token(
        session, token, config.calendar_feed_secret
    )
    if feed is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calendar feed not found.",
        )
    body = await calendar_service.build_calendar_ics(
        session,
        feed.user_id,
        include_due=include_due,
        include_planned=include_planned,
    )
    return Response(
        content=body,
        media_type="text/calendar; charset=utf-8",
        headers={
            "Content-Disposition": 'inline; filename="atlas.ics"',
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Robots-Tag": "noindex, nofollow",
        },
    )
