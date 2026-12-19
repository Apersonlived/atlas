"""Focus session lifecycle and interruption business logic."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import FocusInterruption, FocusSession, Task
from app.models.enums import FocusSessionStatus
from app.schemas.focus import (
    FocusEndRequest,
    FocusInterruptionCreate,
    FocusInterruptionRead,
    FocusSessionRead,
    FocusSessionStart,
)

OPEN_STATUSES = (FocusSessionStatus.ACTIVE, FocusSessionStatus.PAUSED)
FINISHED_STATUSES = (FocusSessionStatus.COMPLETED, FocusSessionStatus.ABANDONED)


class UnknownFocusTaskError(Exception):
    """Raised when a session references a task the account does not own."""


class ActiveSessionExistsError(Exception):
    """Raised when the account already has an active or paused session."""

    def __init__(self, existing: FocusSession | None) -> None:
        super().__init__("The account already has an open focus session.")
        self.existing = existing


class FocusSessionStateError(Exception):
    """Raised when a transition is not allowed from the current status."""


def _now() -> datetime:
    return datetime.now(UTC)


def _seconds_between(start: datetime, end: datetime) -> int:
    return max(0, int((end - start).total_seconds()))


def _load_statement(user_id: int, session_id: int):
    return (
        select(FocusSession)
        .options(selectinload(FocusSession.interruptions))
        .where(FocusSession.id == session_id, FocusSession.user_id == user_id)
        .execution_options(populate_existing=True)
    )


async def _load(
    session: AsyncSession, user_id: int, session_id: int
) -> FocusSession | None:
    return await session.scalar(_load_statement(user_id, session_id))


async def get_session(
    session: AsyncSession, user_id: int, session_id: int
) -> FocusSession | None:
    """Return one session with interruptions only when the account owns it."""

    return await _load(session, user_id, session_id)


async def get_active_session(
    session: AsyncSession, user_id: int
) -> FocusSession | None:
    """Return the account's active or paused session, if one exists."""

    statement = (
        select(FocusSession)
        .options(selectinload(FocusSession.interruptions))
        .where(
            FocusSession.user_id == user_id,
            FocusSession.status.in_(OPEN_STATUSES),
        )
        .execution_options(populate_existing=True)
    )
    return await session.scalar(statement)


async def list_sessions(
    session: AsyncSession,
    user_id: int,
    *,
    status: FocusSessionStatus | None = None,
    task_id: int | None = None,
    limit: int = 50,
) -> list[FocusSession]:
    """Return the account's sessions, newest first, with interruptions."""

    statement = (
        select(FocusSession)
        .options(selectinload(FocusSession.interruptions))
        .where(FocusSession.user_id == user_id)
        .order_by(FocusSession.started_at.desc(), FocusSession.id.desc())
        .limit(limit)
        .execution_options(populate_existing=True)
    )
    if status is not None:
        statement = statement.where(FocusSession.status == status)
    if task_id is not None:
        statement = statement.where(FocusSession.task_id == task_id)
    return list((await session.scalars(statement)).all())


async def start_session(
    session: AsyncSession,
    user_id: int,
    payload: FocusSessionStart,
    *,
    now: datetime | None = None,
) -> FocusSession:
    """Start a session on an owned task; only one may be open per account."""

    started = now or _now()
    task = await session.scalar(
        select(Task).where(Task.id == payload.task_id, Task.user_id == user_id)
    )
    if task is None:
        raise UnknownFocusTaskError

    existing = await get_active_session(session, user_id)
    if existing is not None:
        raise ActiveSessionExistsError(existing)

    focus = FocusSession(
        user_id=user_id,
        task_id=task.id,
        task_title=task.title,
        planned_minutes=payload.planned_minutes,
        status=FocusSessionStatus.ACTIVE,
        started_at=started,
        paused_seconds=0,
    )
    session.add(focus)
    try:
        await session.commit()
    except IntegrityError:
        # Another request started a session first; return that one.
        await session.rollback()
        existing = await get_active_session(session, user_id)
        raise ActiveSessionExistsError(existing) from None

    loaded = await _load(session, user_id, focus.id)
    assert loaded is not None
    return loaded


async def pause_session(
    session: AsyncSession,
    focus: FocusSession,
    *,
    now: datetime | None = None,
) -> FocusSession:
    """Pause an active session; paused time is excluded from actual focus."""

    if focus.status != FocusSessionStatus.ACTIVE:
        raise FocusSessionStateError("Only an active session can be paused.")

    focus.status = FocusSessionStatus.PAUSED
    focus.paused_at = now or _now()
    await session.commit()
    loaded = await _load(session, focus.user_id, focus.id)
    assert loaded is not None
    return loaded


async def resume_session(
    session: AsyncSession,
    focus: FocusSession,
    *,
    now: datetime | None = None,
) -> FocusSession:
    """Resume a paused session and bank the paused span."""

    if focus.status != FocusSessionStatus.PAUSED:
        raise FocusSessionStateError("Only a paused session can be resumed.")

    resumed_at = now or _now()
    if focus.paused_at is not None:
        focus.paused_seconds += _seconds_between(focus.paused_at, resumed_at)
    focus.paused_at = None
    focus.status = FocusSessionStatus.ACTIVE
    await session.commit()
    loaded = await _load(session, focus.user_id, focus.id)
    assert loaded is not None
    return loaded


async def _end_session(
    session: AsyncSession,
    focus: FocusSession,
    *,
    status: FocusSessionStatus,
    note: str | None,
    now: datetime | None,
) -> FocusSession:
    if focus.status not in OPEN_STATUSES:
        raise FocusSessionStateError(
            "This focus session has already ended."
        )

    ended_at = now or _now()
    if ended_at < focus.started_at:
        ended_at = focus.started_at

    paused_total = focus.paused_seconds
    if focus.paused_at is not None:
        paused_total += _seconds_between(focus.paused_at, ended_at)

    focus.paused_seconds = paused_total
    focus.paused_at = None
    focus.ended_at = ended_at
    focus.actual_seconds = max(
        0, _seconds_between(focus.started_at, ended_at) - paused_total
    )
    focus.status = status
    focus.closing_note = note
    await session.commit()
    loaded = await _load(session, focus.user_id, focus.id)
    assert loaded is not None
    return loaded


async def finish_session(
    session: AsyncSession,
    focus: FocusSession,
    payload: FocusEndRequest | None = None,
    *,
    now: datetime | None = None,
) -> FocusSession:
    """Complete a session and freeze its actual focus duration."""

    return await _end_session(
        session,
        focus,
        status=FocusSessionStatus.COMPLETED,
        note=payload.note if payload else None,
        now=now,
    )


async def abandon_session(
    session: AsyncSession,
    focus: FocusSession,
    payload: FocusEndRequest | None = None,
    *,
    now: datetime | None = None,
) -> FocusSession:
    """Stop a session without counting it as completed work."""

    return await _end_session(
        session,
        focus,
        status=FocusSessionStatus.ABANDONED,
        note=payload.note if payload else None,
        now=now,
    )


async def record_interruption(
    session: AsyncSession,
    focus: FocusSession,
    payload: FocusInterruptionCreate,
    *,
    now: datetime | None = None,
) -> FocusInterruption:
    """Record a distraction while the session is active or paused."""

    if focus.status not in OPEN_STATUSES:
        raise FocusSessionStateError(
            "Interruptions can only be recorded during an open session."
        )

    created_at = now or _now()
    interruption = FocusInterruption(
        user_id=focus.user_id,
        session_id=focus.id,
        category=payload.category,
        note=payload.note,
        created_at=created_at,
        updated_at=created_at,
    )
    session.add(interruption)
    await session.commit()
    await session.refresh(interruption)
    return interruption


async def list_interruptions(
    session: AsyncSession, user_id: int, session_id: int
) -> list[FocusInterruption]:
    """List one owned session's interruptions in recording order."""

    statement = (
        select(FocusInterruption)
        .where(
            FocusInterruption.user_id == user_id,
            FocusInterruption.session_id == session_id,
        )
        .order_by(FocusInterruption.id)
    )
    return list((await session.scalars(statement)).all())


def _elapsed_seconds(focus: FocusSession, now: datetime) -> int:
    if focus.status in FINISHED_STATUSES:
        return focus.actual_seconds or 0
    if focus.status == FocusSessionStatus.PAUSED:
        end = focus.paused_at or now
        return max(
            0, _seconds_between(focus.started_at, end) - focus.paused_seconds
        )
    return max(
        0, _seconds_between(focus.started_at, now) - focus.paused_seconds
    )


def serialize_session(
    focus: FocusSession, *, now: datetime | None = None
) -> FocusSessionRead:
    """Attach derived timer values and ordered interruptions for the API."""

    current = now or _now()
    elapsed = _elapsed_seconds(focus, current)
    planned_seconds = (
        focus.planned_minutes * 60 if focus.planned_minutes is not None else None
    )
    remaining = (
        max(planned_seconds - elapsed, 0) if planned_seconds is not None else None
    )
    overtime = (
        max(elapsed - planned_seconds, 0) if planned_seconds is not None else None
    )
    interruptions = sorted(focus.interruptions, key=lambda row: row.id)
    return FocusSessionRead(
        id=focus.id,
        task_id=focus.task_id,
        task_title=focus.task_title,
        planned_minutes=focus.planned_minutes,
        status=focus.status,
        started_at=focus.started_at,
        ended_at=focus.ended_at,
        paused_at=focus.paused_at,
        paused_seconds=focus.paused_seconds,
        actual_seconds=focus.actual_seconds,
        closing_note=focus.closing_note,
        elapsed_seconds=elapsed,
        remaining_seconds=remaining,
        overtime_seconds=overtime,
        interruptions=[
            FocusInterruptionRead.model_validate(item)
            for item in interruptions
        ],
        created_at=focus.created_at,
        updated_at=focus.updated_at,
    )
