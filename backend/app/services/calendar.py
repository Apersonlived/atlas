"""Calendar export, stable ICS feed events, and token lifecycle."""

import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Literal

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import CalendarEvent, CalendarFeed, DailyPlan, Project, Task, User
from app.schemas.calendar import (
    CalendarUpcomingDay,
    CalendarUpcomingEvent,
    CalendarUpcomingRead,
)
from app.services import settings as settings_service


class CalendarNotConfiguredError(Exception):
    """Raised when the server has no calendar feed signing secret."""


class FeedAlreadyActiveError(Exception):
    """Raised when creating a feed while one is already active."""


class FeedNotActiveError(Exception):
    """Raised when rotating a feed that is not active."""


@dataclass
class CalendarEventData:
    """One all-day event before sequence and ICS formatting."""

    uid: str
    kind: Literal["due", "plan"]
    date: date
    title: str
    lines: list[str]
    sequence: int = 0
    last_modified: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )


# --- Token signing and validation -------------------------------------------


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def build_feed_token(secret: str, user_id: int, nonce: str) -> str:
    """Sign a URL-safe feed token containing the account id and nonce."""

    if not secret:
        raise CalendarNotConfiguredError
    payload = json.dumps(
        {"v": 1, "u": user_id, "n": nonce},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    payload_b64 = _b64encode(payload)
    signature = hmac.new(
        secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256
    ).digest()
    return f"{payload_b64}.{_b64encode(signature)}"


def parse_feed_token(token: str, secret: str | None) -> tuple[int, str] | None:
    """Return `(user_id, nonce)` for a valid signature, otherwise None."""

    if not secret or not token or len(token) > 1024:
        return None
    parts = token.split(".")
    if len(parts) != 2:
        return None
    payload_b64, signature_b64 = parts
    if not payload_b64.isascii() or not signature_b64.isascii():
        return None
    try:
        expected = hmac.new(
            secret.encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
    except Exception:
        return None
    try:
        provided = _b64decode(signature_b64)
    except Exception:
        return None
    if not hmac.compare_digest(expected, provided):
        return None
    try:
        payload = json.loads(_b64decode(payload_b64).decode("utf-8"))
    except Exception:
        return None
    if not isinstance(payload, dict) or payload.get("v") != 1:
        return None
    user_id = payload.get("u")
    nonce = payload.get("n")
    if (
        not isinstance(user_id, int)
        or isinstance(user_id, bool)
        or not isinstance(nonce, str)
        or not nonce
    ):
        return None
    return user_id, nonce


def build_feed_url(base_url: str, token: str) -> str:
    """Build the public subscription URL for a feed token."""

    return f"{base_url.rstrip('/')}/api/calendar/feed/{token}.ics"


async def _lock_user(session: AsyncSession, user_id: int) -> None:
    await session.execute(
        select(User.id).where(User.id == user_id).with_for_update()
    )


async def get_feed(
    session: AsyncSession, user_id: int
) -> CalendarFeed | None:
    """Return the account's feed row, active or revoked."""

    return await session.scalar(
        select(CalendarFeed)
        .where(CalendarFeed.user_id == user_id)
        .execution_options(populate_existing=True)
    )


async def create_feed(
    session: AsyncSession,
    user_id: int,
    secret: str | None,
    *,
    now: datetime | None = None,
) -> CalendarFeed:
    """Activate a new feed token for an account with no active feed."""

    if not secret:
        raise CalendarNotConfiguredError
    await _lock_user(session, user_id)
    feed = await get_feed(session, user_id)
    if feed is not None and feed.token_nonce:
        raise FeedAlreadyActiveError
    stamp = settings_service.ensure_utc(now)
    if feed is None:
        feed = CalendarFeed(user_id=user_id)
        session.add(feed)
    feed.token_nonce = secrets.token_urlsafe(24)
    feed.token_created_at = stamp
    await session.commit()
    await session.refresh(feed)
    return feed


async def rotate_feed(
    session: AsyncSession,
    user_id: int,
    secret: str | None,
    *,
    now: datetime | None = None,
) -> CalendarFeed:
    """Replace the active feed token, invalidating the previous one."""

    if not secret:
        raise CalendarNotConfiguredError
    await _lock_user(session, user_id)
    feed = await get_feed(session, user_id)
    if feed is None or not feed.token_nonce:
        raise FeedNotActiveError
    feed.token_nonce = secrets.token_urlsafe(24)
    feed.token_created_at = settings_service.ensure_utc(now)
    await session.commit()
    await session.refresh(feed)
    return feed


async def revoke_feed(session: AsyncSession, user_id: int) -> bool:
    """Disable feed access; return whether an active token was revoked."""

    await _lock_user(session, user_id)
    feed = await get_feed(session, user_id)
    if feed is None or not feed.token_nonce:
        await session.commit()
        return False
    feed.token_nonce = None
    feed.token_created_at = None
    await session.commit()
    return True


async def validate_feed_token(
    session: AsyncSession, token: str, secret: str | None
) -> CalendarFeed | None:
    """Resolve an active feed when the token is signed and current."""

    parsed = parse_feed_token(token, secret)
    if parsed is None:
        return None
    user_id, nonce = parsed
    feed = await session.scalar(
        select(CalendarFeed).where(
            CalendarFeed.user_id == user_id,
            CalendarFeed.token_nonce == nonce,
        )
    )
    if feed is None or not feed.token_nonce:
        return None
    if not hmac.compare_digest(feed.token_nonce, nonce):
        return None
    return feed


def feed_status_url(
    feed: CalendarFeed | None,
    secret: str | None,
    base_url: str,
) -> str | None:
    """Reconstruct the active subscription URL without storing the token."""

    if feed is None or not feed.token_nonce or not secret:
        return None
    token = build_feed_token(secret, feed.user_id, feed.token_nonce)
    return build_feed_url(base_url, token)


# --- Event construction ------------------------------------------------------


def _task_event(
    user_id: int, task: Task, project_title: str | None
) -> CalendarEventData:
    lines = [
        "Task due date",
        f"Status: {task.status.value}",
        f"Priority: {task.priority.value}",
    ]
    if task.estimated_minutes is not None:
        lines.append(f"Estimate: {task.estimated_minutes} min")
    if project_title:
        lines.append(f"Project: {project_title}")
    if task.description and task.description.strip():
        note = " ".join(task.description.split())
        lines.append(f"Notes: {note[:500]}")
    assert task.due_date is not None
    return CalendarEventData(
        uid=f"atlas-{user_id}-task-{task.id}-due@atlas.local",
        kind="due",
        date=task.due_date,
        title=task.title,
        lines=lines,
    )


def _plan_event(user_id: int, plan: DailyPlan) -> CalendarEventData:
    items = sorted(plan.items, key=lambda item: (item.sort_order, item.id))
    if not items:
        lines = ["No items planned."]
    else:
        lines = []
        for item in items:
            marker = "MIT: " if item.is_mit else ""
            minutes = (
                f" ({item.planned_minutes} min)"
                if item.planned_minutes is not None
                else ""
            )
            lines.append(f"{marker}{item.task_title}{minutes}")
    return CalendarEventData(
        uid=(
            f"atlas-{user_id}-plan-{plan.plan_date.isoformat()}@atlas.local"
        ),
        kind="plan",
        date=plan.plan_date,
        title="Daily plan",
        lines=lines,
    )


async def build_calendar_events(
    session: AsyncSession,
    user_id: int,
    *,
    include_due: bool = True,
    include_planned: bool = True,
) -> list[CalendarEventData]:
    """Build deterministic all-day events for due tasks and daily plans."""

    events: list[CalendarEventData] = []

    if include_due:
        rows = (
            await session.execute(
                select(Task, Project.title)
                .outerjoin(
                    Project,
                    and_(
                        Task.project_id == Project.id,
                        Project.user_id == user_id,
                    ),
                )
                .where(
                    Task.user_id == user_id,
                    Task.due_date.is_not(None),
                )
                .order_by(Task.due_date, Task.id)
            )
        ).all()
        events.extend(
            _task_event(user_id, task, project_title)
            for task, project_title in rows
        )

    if include_planned:
        plans = (
            await session.scalars(
                select(DailyPlan)
                .options(selectinload(DailyPlan.items))
                .where(
                    DailyPlan.user_id == user_id,
                    DailyPlan.is_rest_day.is_(False),
                )
                .order_by(DailyPlan.plan_date, DailyPlan.id)
                .execution_options(populate_existing=True)
            )
        ).all()
        events.extend(_plan_event(user_id, plan) for plan in plans)

    events.sort(key=lambda event: (event.date, event.uid))
    return events


def _event_content_hash(event: CalendarEventData) -> str:
    payload = "\n".join(
        [
            event.uid,
            event.kind,
            event.date.isoformat(),
            event.title,
            *event.lines,
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


async def sync_event_sequences(
    session: AsyncSession,
    user_id: int,
    events: list[CalendarEventData],
    *,
    now: datetime | None = None,
) -> list[CalendarEventData]:
    """Assign stable UIDs and increment sequence only on content changes."""

    await _lock_user(session, user_id)
    rows = (
        await session.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.user_id == user_id)
            .execution_options(populate_existing=True)
        )
    ).all()
    by_uid = {row.event_uid: row for row in rows}
    stamp = settings_service.ensure_utc(now)

    for event in events:
        digest = _event_content_hash(event)
        row = by_uid.get(event.uid)
        if row is None:
            row = CalendarEvent(
                user_id=user_id,
                event_uid=event.uid,
                sequence=0,
                content_hash=digest,
                last_modified=stamp,
            )
            session.add(row)
            by_uid[event.uid] = row
        elif row.content_hash != digest:
            row.sequence += 1
            row.content_hash = digest
            row.last_modified = stamp
        event.sequence = row.sequence
        event.last_modified = row.last_modified

    await session.commit()
    return events


# --- ICS serialization -------------------------------------------------------


def _escape_text(value: str) -> str:
    text = value.replace("\r\n", "\n").replace("\r", "\n")
    text = (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )
    return text


def _fold_line(line: str) -> str:
    """Fold a content line at 75 UTF-8 octets with CRLF continuation."""

    if len(line.encode("utf-8")) <= 75:
        return line
    chunks: list[str] = []
    current = ""
    current_bytes = 0
    for char in line:
        char_bytes = len(char.encode("utf-8"))
        if current_bytes + char_bytes > 75:
            chunks.append(current)
            current = " " + char
            current_bytes = 1 + char_bytes
        else:
            current += char
            current_bytes += char_bytes
    chunks.append(current)
    return "\r\n".join(chunks)


def _ics_timestamp(value: datetime) -> str:
    return settings_service.ensure_utc(value).strftime("%Y%m%dT%H%M%SZ")


def _event_ics_lines(event: CalendarEventData) -> list[str]:
    start = event.date.strftime("%Y%m%d")
    end = (event.date + timedelta(days=1)).strftime("%Y%m%d")
    stamp = _ics_timestamp(event.last_modified)
    lines = [
        "BEGIN:VEVENT",
        f"UID:{event.uid}",
        f"DTSTAMP:{stamp}",
        f"LAST-MODIFIED:{stamp}",
        f"SEQUENCE:{event.sequence}",
        f"DTSTART;VALUE=DATE:{start}",
        f"DTEND;VALUE=DATE:{end}",
        f"SUMMARY:{_escape_text(event.title)}",
    ]
    if event.lines:
        lines.append(
            f"DESCRIPTION:{_escape_text(chr(10).join(event.lines))}"
        )
    lines.extend(["TRANSP:TRANSPARENT", "END:VEVENT"])
    return lines


def render_ics(events: list[CalendarEventData]) -> str:
    """Serialize events to deterministic RFC 5545 text."""

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//ATLAS//ATLAS Calendar//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:ATLAS",
        "X-WR-CALDESC:Due dates and daily plans from ATLAS",
        "REFRESH-INTERVAL;VALUE=DURATION:PT1H",
        "X-PUBLISHED-TTL:PT1H",
    ]
    for event in sorted(events, key=lambda item: (item.date, item.uid)):
        lines.extend(_event_ics_lines(event))
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold_line(line) for line in lines) + "\r\n"


async def build_calendar_ics(
    session: AsyncSession,
    user_id: int,
    *,
    include_due: bool = True,
    include_planned: bool = True,
    now: datetime | None = None,
) -> str:
    """Build the ICS document and update sequence numbers when needed."""

    events = await build_calendar_events(
        session,
        user_id,
        include_due=include_due,
        include_planned=include_planned,
    )
    events = await sync_event_sequences(session, user_id, events, now=now)
    return render_ics(events)


# --- Upcoming preview --------------------------------------------------------


async def build_upcoming(
    session: AsyncSession,
    user_id: int,
    *,
    days: int = 7,
    include_due: bool = True,
    include_planned: bool = True,
    now: datetime | None = None,
) -> CalendarUpcomingRead:
    """Return a grouped read-only view of the next `days` calendar days."""

    timezone_name, _ = await settings_service.get_preferences(session, user_id)
    local_now = settings_service.account_local_now(timezone_name, now)
    from_date = local_now.date()
    to_date = from_date + timedelta(days=days - 1)

    events = await build_calendar_events(
        session,
        user_id,
        include_due=include_due,
        include_planned=include_planned,
    )
    grouped: dict[date, list[CalendarUpcomingEvent]] = {}
    for event in events:
        if from_date <= event.date <= to_date:
            grouped.setdefault(event.date, []).append(
                CalendarUpcomingEvent(
                    kind=event.kind,
                    title=event.title,
                    lines=event.lines,
                )
            )

    return CalendarUpcomingRead(
        from_date=from_date,
        to_date=to_date,
        days=[
            CalendarUpcomingDay(date=day, events=grouped[day])
            for day in sorted(grouped)
        ],
    )
