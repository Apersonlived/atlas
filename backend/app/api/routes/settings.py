"""Commitment and notification settings routes."""

from fastapi import APIRouter, HTTPException

from app.api.deps import AppSettings, CurrentSession, CurrentUser
from app.schemas.notification import (
    NotificationSettingsRead,
    NotificationSettingsUpdate,
)
from app.schemas.settings import (
    CommitmentSettingsRead,
    CommitmentSettingsUpdate,
)
from app.services import notifications as notification_service
from app.services import settings as settings_service

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/commitment", response_model=CommitmentSettingsRead)
async def get_commitment_settings(
    session: CurrentSession,
    current_user: CurrentUser,
) -> CommitmentSettingsRead:
    """Return planning limits, momentum, timezone, and week start."""

    settings = await settings_service.get_commitment_settings(
        session, current_user.id
    )
    return CommitmentSettingsRead.model_validate(settings)


@router.patch("/commitment", response_model=CommitmentSettingsRead)
async def update_commitment_settings(
    payload: CommitmentSettingsUpdate,
    session: CurrentSession,
    current_user: CurrentUser,
) -> CommitmentSettingsRead:
    """Update planning limits, momentum, timezone, or week start."""

    settings = await settings_service.update_commitment_settings(
        session, current_user.id, payload
    )
    return CommitmentSettingsRead.model_validate(settings)


@router.get("/notifications", response_model=NotificationSettingsRead)
async def get_notification_settings(
    session: CurrentSession,
    current_user: CurrentUser,
) -> NotificationSettingsRead:
    """Return the account's notification configuration."""

    row = await notification_service.get_notification_settings(
        session, current_user.id
    )
    return NotificationSettingsRead.model_validate(row)


@router.patch("/notifications", response_model=NotificationSettingsRead)
async def update_notification_settings(
    payload: NotificationSettingsUpdate,
    config: AppSettings,
    session: CurrentSession,
    current_user: CurrentUser,
) -> NotificationSettingsRead:
    """Update channel, destination, quiet hours, cap, or trigger times."""

    try:
        row = await notification_service.update_notification_settings(
            session, current_user.id, payload, config
        )
    except notification_service.NotificationConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return NotificationSettingsRead.model_validate(row)
