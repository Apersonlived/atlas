"""Commitment settings, account timezone, and week-start business logic."""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CommitmentSettings
from app.schemas.settings import CommitmentSettingsUpdate

DEFAULT_ACTIVE_PROJECT_LIMIT = 3
DEFAULT_DAILY_CAPACITY_MINUTES = 180
DEFAULT_TIMEZONE = "UTC"
DEFAULT_WEEK_START = 0


def ensure_utc(value: datetime | None = None) -> datetime:
    """Return an aware UTC timestamp; naive values are treated as UTC."""

    resolved = value or datetime.now(UTC)
    if resolved.tzinfo is None or resolved.utcoffset() is None:
        return resolved.replace(tzinfo=UTC)
    return resolved.astimezone(UTC)


def resolve_timezone(name: str | None) -> ZoneInfo:
    """Resolve an IANA timezone name, falling back to UTC."""

    try:
        return ZoneInfo(name or DEFAULT_TIMEZONE)
    except Exception:
        return ZoneInfo(DEFAULT_TIMEZONE)


def account_local_now(
    timezone_name: str | None, now: datetime | None = None
) -> datetime:
    """Convert an instant to the account's local timezone."""

    return ensure_utc(now).astimezone(resolve_timezone(timezone_name))


def account_today(
    timezone_name: str | None, now: datetime | None = None
) -> date:
    """Return the calendar date in the account's timezone."""

    return account_local_now(timezone_name, now).date()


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
            timezone=DEFAULT_TIMEZONE,
            week_start=DEFAULT_WEEK_START,
        )
        .on_conflict_do_nothing(index_elements=[CommitmentSettings.user_id])
    )
    await session.commit()

    settings = await session.scalar(statement)
    if settings is None:
        raise RuntimeError("Commitment settings could not be created.")
    return settings


async def get_preferences(
    session: AsyncSession, user_id: int
) -> tuple[str, int]:
    """Read timezone and week start without creating a settings row."""

    row = (
        await session.execute(
            select(CommitmentSettings.timezone, CommitmentSettings.week_start)
            .where(CommitmentSettings.user_id == user_id)
        )
    ).one_or_none()
    if row is None:
        return DEFAULT_TIMEZONE, DEFAULT_WEEK_START
    return row.timezone, row.week_start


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
