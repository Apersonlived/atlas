"""Commitment settings business logic."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CommitmentSettings
from app.schemas.settings import CommitmentSettingsUpdate

DEFAULT_ACTIVE_PROJECT_LIMIT = 3
DEFAULT_DAILY_CAPACITY_MINUTES = 180


async def get_commitment_settings(
    session: AsyncSession, user_id: int
) -> CommitmentSettings:
    """Return the account's settings, creating the defaults on first use."""

    settings = await session.scalar(
        select(CommitmentSettings).where(
            CommitmentSettings.user_id == user_id
        )
    )
    if settings is None:
        settings = CommitmentSettings(
            user_id=user_id,
            active_project_limit=DEFAULT_ACTIVE_PROJECT_LIMIT,
            daily_capacity_minutes=DEFAULT_DAILY_CAPACITY_MINUTES,
            momentum_enabled=False,
        )
        session.add(settings)
        await session.commit()
        await session.refresh(settings)
    return settings


async def update_commitment_settings(
    session: AsyncSession,
    user_id: int,
    payload: CommitmentSettingsUpdate,
) -> CommitmentSettings:
    """Apply supplied settings fields and return the row."""

    settings = await get_commitment_settings(session, user_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(settings, field, value)
    await session.commit()
    await session.refresh(settings)
    return settings
