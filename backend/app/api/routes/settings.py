"""Commitment settings routes."""

from fastapi import APIRouter

from app.api.deps import CurrentSession, CurrentUser
from app.schemas.settings import (
    CommitmentSettingsRead,
    CommitmentSettingsUpdate,
)
from app.services import settings as settings_service

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/commitment", response_model=CommitmentSettingsRead)
async def get_commitment_settings(
    session: CurrentSession,
    current_user: CurrentUser,
) -> CommitmentSettingsRead:
    """Return planning limits and the opt-in momentum preference."""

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
    """Update planning limits or the momentum preference."""

    settings = await settings_service.update_commitment_settings(
        session, current_user.id, payload
    )
    return CommitmentSettingsRead.model_validate(settings)
