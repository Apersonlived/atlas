"""Notification log, test send, and secret-protected dispatch routes."""

import secrets

from fastapi import APIRouter, Header, HTTPException, Query

from app.api.deps import AppSettings, CurrentSession, CurrentUser
from app.schemas.notification import (
    NotificationDispatchRead,
    NotificationLogRead,
    NotificationTestRead,
)
from app.services import notification_adapters
from app.services import notifications as notification_service

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/log", response_model=list[NotificationLogRead])
async def list_notification_log(
    session: CurrentSession,
    current_user: CurrentUser,
    limit: int = Query(default=50, ge=1, le=200),
) -> list[NotificationLogRead]:
    """List recent delivery outcomes for the current account."""

    rows = await notification_service.list_notification_logs(
        session, current_user.id, limit=limit
    )
    return [NotificationLogRead.model_validate(row) for row in rows]


@router.post("/test", response_model=NotificationTestRead)
async def send_test_notification(
    config: AppSettings,
    session: CurrentSession,
    current_user: CurrentUser,
) -> NotificationTestRead:
    """Send a test message through the account's configured channel."""

    try:
        log = await notification_service.send_test_notification(
            session, current_user.id, config
        )
    except notification_service.NotificationConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except notification_adapters.NotificationDeliveryError as exc:
        raise HTTPException(
            status_code=502,
            detail="Test notification could not be delivered.",
        ) from exc
    return NotificationTestRead(
        status=log.status,
        detail=log.detail or "Test notification sent.",
    )


@router.post("/dispatch", response_model=NotificationDispatchRead)
async def dispatch_notifications(
    config: AppSettings,
    session: CurrentSession,
    x_dispatch_secret: str | None = Header(
        default=None, alias="X-Dispatch-Secret"
    ),
) -> NotificationDispatchRead:
    """Dispatch due notifications for every account; requires shared secret."""

    expected = config.notification_dispatch_secret
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Notification dispatch is not configured.",
        )
    if not x_dispatch_secret or not secrets.compare_digest(
        x_dispatch_secret, expected
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid dispatch secret.",
        )
    return await notification_service.dispatch_due_notifications(
        session, config
    )
