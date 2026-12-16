"""Commitment settings business logic."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CommitmentSettings
from app.schemas.settings import CommitmentSettingsUpdate

DEFAULT_ACTIVE_PROJECT_LIMIT = 3
DEFAULT_DAILY_CAPACITY_MINUTES = 180


async def get_commitment_settings(
    session: AsyncSession, user_id: int
) -> CommitmentSettings:
    """Return the account's settings, creating the defaults on first use.

    A fresh account can load Today, Overview, and the guard in parallel, so
    creation uses `ON CONFLICT DO NOTHING` and then re-reads the row instead
    of racing two inserts against the unique `user_id` index.
    """

    statement = select(CommitmentSettings).where(
        CommitmentSettings.user_id == user_id
    )
    settings = await session.scalar(statement)
    if settings is not None:
        return settings

    await session.execute(
        insert(CommitmentSettings)
        .values(
            user_id=user_id,
            active_project_limit=DEFAULT_ACTIVE_PROJECT_LIMIT,
            daily_capacity_minutes=DEFAULT_DAILY_CAPACITY_MINUTES,
            momentum_enabled=False,
        )
        .on_conflict_do_nothing(index_elements=[CommitmentSettings.user_id])
    )
    await session.commit()

    settings = await session.scalar(statement)
    if settings is None:
        raise RuntimeError("Commitment settings could not be created.")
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
