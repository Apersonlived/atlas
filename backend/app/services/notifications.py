"""Notification settings, deterministic triggers, dispatch, and scheduler."""

import asyncio
import logging
import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.models import (
    DailyPlan,
    NotificationLog,
    NotificationSettings,
    Task,
)
from app.models.enums import (
    NotificationChannel,
    NotificationEventType,
    NotificationStatus,
    TaskStatus,
)
from app.schemas.notification import (
    NotificationDispatchRead,
    NotificationSettingsUpdate,
)
from app.services import notification_adapters
from app.services import settings as settings_service

logger = logging.getLogger(__name__)

DEFAULT_DAILY_CAP = 5
DEFAULT_QUIET_START = time(22, 0)
DEFAULT_QUIET_END = time(7, 0)
DEFAULT_MISSING_PLAN_TIME = time(9, 0)
DEFAULT_MIT_NOT_STARTED_TIME = time(11, 0)
DEFAULT_DUE_TODAY_TIME = time(9, 0)
DEFAULT_CLOSE_OUT_TIME = time(19, 0)

NTFY_DESTINATION_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
TELEGRAM_DESTINATION_PATTERN = re.compile(r"^-?[A-Za-z0-9_@]{1,64}$")

EVENT_ORDER = {
    NotificationEventType.MISSING_PLAN: 0,
    NotificationEventType.MIT_NOT_STARTED: 1,
    NotificationEventType.DUE_TODAY: 2,
    NotificationEventType.CLOSE_OUT: 3,
    NotificationEventType.TASK_REMINDER: 4,
    NotificationEventType.TEST: 5,
}


class NotificationConfigError(Exception):
    """Raised when notification preferences are incomplete or invalid."""


@dataclass
class _Candidate:
    event_type: NotificationEventType
    event_key: str
    event_date: date
    scheduled_time: time
    message: str


def _naive_time(value: time) -> time:
    return value.replace(tzinfo=None) if value.tzinfo else value


def _fallback_destination(channel: NotificationChannel, config: Settings) -> str | None:
    if channel == NotificationChannel.NTFY:
        return (config.ntfy_topic or "").strip() or None
    return (config.telegram_chat_id or "").strip() or None


def _validate_destination(
    channel: NotificationChannel, destination: str
) -> str:
    cleaned = destination.strip()
    if not cleaned:
        raise NotificationConfigError("Set a destination for notifications.")
    if channel == NotificationChannel.NTFY:
        if not NTFY_DESTINATION_PATTERN.match(cleaned):
            raise NotificationConfigError(
                "ntfy topics use letters, numbers, hyphens, and underscores."
            )
    elif not TELEGRAM_DESTINATION_PATTERN.match(cleaned):
        raise NotificationConfigError(
            "Telegram chat ids are numeric or start with @."
        )
    return cleaned


def is_quiet_time(local_time: time, start: time, end: time) -> bool:
    """Return whether a local time falls inside the quiet window."""

    current = local_time.replace(tzinfo=None)
    start = start.replace(tzinfo=None)
    end = end.replace(tzinfo=None)
    if start == end:
        return False
    if start < end:
        return start <= current < end
    return current >= start or current < end


async def get_notification_settings(
    session: AsyncSession, user_id: int
) -> NotificationSettings:
    """Return the account's notification row, creating defaults on first use."""

    statement = select(NotificationSettings).where(
        NotificationSettings.user_id == user_id
    )
    row = await session.scalar(statement)
    if row is not None:
        return row

    await session.execute(
        insert(NotificationSettings)
        .values(
            user_id=user_id,
            enabled=False,
            channel=NotificationChannel.NTFY,
            destination=None,
            quiet_hours_enabled=True,
            quiet_start=DEFAULT_QUIET_START,
            quiet_end=DEFAULT_QUIET_END,
            daily_cap=DEFAULT_DAILY_CAP,
            missing_plan_time=DEFAULT_MISSING_PLAN_TIME,
            mit_not_started_time=DEFAULT_MIT_NOT_STARTED_TIME,
            due_today_time=DEFAULT_DUE_TODAY_TIME,
            close_out_time=DEFAULT_CLOSE_OUT_TIME,
        )
        .on_conflict_do_nothing(
            index_elements=[NotificationSettings.user_id]
        )
    )
    await session.commit()
    row = await session.scalar(statement)
    if row is None:
        raise RuntimeError("Notification settings could not be created.")
    return row


async def update_notification_settings(
    session: AsyncSession,
    user_id: int,
    payload: NotificationSettingsUpdate,
    config: Settings,
) -> NotificationSettings:
    """Validate and apply a partial notification settings update."""

    row = await get_notification_settings(session, user_id)
    updates = payload.model_dump(exclude_unset=True)
    merged: dict[str, object] = {
        "enabled": row.enabled,
        "channel": row.channel,
        "destination": row.destination,
        "quiet_hours_enabled": row.quiet_hours_enabled,
        "quiet_start": row.quiet_start,
        "quiet_end": row.quiet_end,
        "daily_cap": row.daily_cap,
        "missing_plan_time": row.missing_plan_time,
        "mit_not_started_time": row.mit_not_started_time,
        "due_today_time": row.due_today_time,
        "close_out_time": row.close_out_time,
    }
    merged.update(updates)

    channel = merged["channel"]
    destination = merged["destination"]
    if destination is not None:
        destination = str(destination).strip() or None
    if destination is not None:
        destination = _validate_destination(channel, destination)

    if merged["enabled"]:
        effective = destination or _fallback_destination(channel, config)
        if not effective:
            raise NotificationConfigError(
                "Set a destination before enabling notifications."
            )
        _validate_destination(channel, effective)

    if merged["quiet_hours_enabled"] and (
        _naive_time(merged["quiet_start"]) == _naive_time(merged["quiet_end"])
    ):
        raise NotificationConfigError(
            "Quiet hours start and end must differ."
        )

    row.enabled = bool(merged["enabled"])
    row.channel = channel
    row.destination = destination
    row.quiet_hours_enabled = bool(merged["quiet_hours_enabled"])
    row.quiet_start = merged["quiet_start"]
    row.quiet_end = merged["quiet_end"]
    row.daily_cap = merged["daily_cap"]
    row.missing_plan_time = merged["missing_plan_time"]
    row.mit_not_started_time = merged["mit_not_started_time"]
    row.due_today_time = merged["due_today_time"]
    row.close_out_time = merged["close_out_time"]
    await session.commit()
    await session.refresh(row)
    return row


async def list_notification_logs(
    session: AsyncSession, user_id: int, *, limit: int = 50
) -> list[NotificationLog]:
    """Return recent notification outcomes, newest first."""

    rows = await session.scalars(
        select(NotificationLog)
        .where(NotificationLog.user_id == user_id)
        .order_by(NotificationLog.created_at.desc(), NotificationLog.id.desc())
        .limit(limit)
    )
    return list(rows.all())


def _system_candidates(
    row: NotificationSettings,
    *,
    local_date: date,
    local_time: time,
    plan: DailyPlan | None,
    task_statuses: dict[int, TaskStatus],
    open_due_today: int,
) -> list[_Candidate]:
    candidates: list[_Candidate] = []

    if _naive_time(local_time) >= _naive_time(row.missing_plan_time) and plan is None:
        candidates.append(
            _Candidate(
                event_type=NotificationEventType.MISSING_PLAN,
                event_key="system:missing_plan",
                event_date=local_date,
                scheduled_time=_naive_time(row.missing_plan_time),
                message=(
                    "No daily plan yet. Take a minute to shape today in ATLAS."
                ),
            )
        )

    if (
        plan is not None
        and not plan.is_rest_day
        and _naive_time(local_time) >= _naive_time(row.mit_not_started_time)
    ):
        mit_item = next((item for item in plan.items if item.is_mit), None)
        if mit_item is not None and mit_item.task_id is not None:
            status = task_statuses.get(mit_item.task_id)
            if status == TaskStatus.TODO:
                candidates.append(
                    _Candidate(
                        event_type=NotificationEventType.MIT_NOT_STARTED,
                        event_key="system:mit_not_started",
                        event_date=local_date,
                        scheduled_time=_naive_time(row.mit_not_started_time),
                        message=(
                            "Your most important task for today has not been "
                            "started yet."
                        ),
                    )
                )

    if (
        _naive_time(local_time) >= _naive_time(row.due_today_time)
        and open_due_today > 0
    ):
        noun = "task" if open_due_today == 1 else "tasks"
        candidates.append(
            _Candidate(
                event_type=NotificationEventType.DUE_TODAY,
                event_key="system:due_today",
                event_date=local_date,
                scheduled_time=_naive_time(row.due_today_time),
                message=f"{open_due_today} open {noun} due today.",
            )
        )

    has_unfinished_plan = bool(
        plan
        and not plan.is_rest_day
        and any(
            item.task_id is None
            or task_statuses.get(item.task_id) != TaskStatus.COMPLETED
            for item in plan.items
        )
    )
    if (
        _naive_time(local_time) >= _naive_time(row.close_out_time)
        and (has_unfinished_plan or open_due_today > 0)
    ):
        candidates.append(
            _Candidate(
                event_type=NotificationEventType.CLOSE_OUT,
                event_key="system:close_out",
                event_date=local_date,
                scheduled_time=_naive_time(row.close_out_time),
                message=(
                    "Time to close out today. Review what is unfinished in "
                    "ATLAS."
                ),
            )
        )

    return candidates


async def _candidates_for_user(
    session: AsyncSession,
    user_id: int,
    row: NotificationSettings,
    timezone_name: str,
    now_utc: datetime,
) -> list[_Candidate]:
    local_now = settings_service.account_local_now(timezone_name, now_utc)
    local_date = local_now.date()
    local_time = _naive_time(local_now.time())

    plan = await session.scalar(
        select(DailyPlan)
        .options(selectinload(DailyPlan.items))
        .where(DailyPlan.user_id == user_id, DailyPlan.plan_date == local_date)
        .execution_options(populate_existing=True)
    )

    task_ids: set[int] = set()
    if plan is not None and not plan.is_rest_day:
        task_ids = {
            item.task_id for item in plan.items if item.task_id is not None
        }
    task_statuses: dict[int, TaskStatus] = {}
    if task_ids:
        rows = (
            await session.execute(
                select(Task.id, Task.status).where(
                    Task.user_id == user_id, Task.id.in_(task_ids)
                )
            )
        ).all()
        task_statuses = {task_id: status for task_id, status in rows}

    open_due_today = int(
        await session.scalar(
            select(func.count(Task.id)).where(
                Task.user_id == user_id,
                Task.status != TaskStatus.COMPLETED,
                Task.due_date == local_date,
            )
        )
        or 0
    )

    candidates = _system_candidates(
        row,
        local_date=local_date,
        local_time=local_time,
        plan=plan,
        task_statuses=task_statuses,
        open_due_today=open_due_today,
    )

    reminders = (
        await session.scalars(
            select(Task)
            .where(
                Task.user_id == user_id,
                Task.reminder_enabled.is_(True),
                Task.reminder_at.is_not(None),
                Task.status != TaskStatus.COMPLETED,
            )
            .order_by(Task.reminder_at, Task.id)
        )
    ).all()
    for task in reminders:
        assert task.reminder_at is not None
        reminder_utc = settings_service.ensure_utc(task.reminder_at)
        if reminder_utc > now_utc:
            continue
        local_reminder = reminder_utc.astimezone(
            settings_service.resolve_timezone(timezone_name)
        )
        if local_reminder.date() != local_date:
            continue
        candidates.append(
            _Candidate(
                event_type=NotificationEventType.TASK_REMINDER,
                event_key=f"task:{task.id}:reminder",
                event_date=local_date,
                scheduled_time=_naive_time(local_reminder.time()),
                message=(
                    "A task reminder is due. Open ATLAS to review it."
                ),
            )
        )

    candidates.sort(
        key=lambda item: (
            item.scheduled_time,
            EVENT_ORDER[item.event_type],
            item.event_key,
        )
    )
    return candidates


async def dispatch_due_notifications(
    session: AsyncSession,
    config: Settings,
    *,
    now: datetime | None = None,
) -> NotificationDispatchRead:
    """Evaluate every enabled account once and deliver due reminders."""

    now_utc = settings_service.ensure_utc(now)
    user_ids = list(
        (
            await session.scalars(
                select(NotificationSettings.user_id)
                .where(NotificationSettings.enabled.is_(True))
                .order_by(NotificationSettings.user_id)
            )
        ).all()
    )

    sent = 0
    skipped = 0
    failed = 0
    deduplicated = 0

    for user_id in user_ids:
        row = await session.scalar(
            select(NotificationSettings)
            .where(
                NotificationSettings.user_id == user_id,
                NotificationSettings.enabled.is_(True),
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if row is None:
            await session.commit()
            continue

        if (
            notification_adapters.effective_destination(row, config) is None
        ):
            await session.commit()
            continue

        timezone_name, _ = await settings_service.get_preferences(
            session, user_id
        )
        local_now = settings_service.account_local_now(timezone_name, now_utc)
        local_date = local_now.date()
        local_time = _naive_time(local_now.time())

        candidates = await _candidates_for_user(
            session, user_id, row, timezone_name, now_utc
        )
        existing_keys = set(
            (
                await session.scalars(
                    select(NotificationLog.event_key).where(
                        NotificationLog.user_id == user_id,
                        NotificationLog.event_date == local_date,
                    )
                )
            ).all()
        )
        sent_today = int(
            await session.scalar(
                select(func.count(NotificationLog.id)).where(
                    NotificationLog.user_id == user_id,
                    NotificationLog.event_date == local_date,
                    NotificationLog.event_type != NotificationEventType.TEST,
                    NotificationLog.status.in_(
                        (NotificationStatus.SENT, NotificationStatus.PENDING)
                    ),
                )
            )
            or 0
        )
        quiet = row.quiet_hours_enabled and is_quiet_time(
            local_time, row.quiet_start, row.quiet_end
        )

        for candidate in candidates:
            if candidate.event_key in existing_keys:
                deduplicated += 1
                continue
            existing_keys.add(candidate.event_key)
            log = NotificationLog(
                user_id=user_id,
                event_type=candidate.event_type,
                event_key=candidate.event_key,
                event_date=candidate.event_date,
                status=NotificationStatus.PENDING,
                detail=None,
            )
            if quiet:
                log.status = NotificationStatus.SKIPPED
                log.detail = "Quiet hours."
                session.add(log)
                skipped += 1
                continue
            if sent_today >= row.daily_cap:
                log.status = NotificationStatus.SKIPPED
                log.detail = "Daily cap reached."
                session.add(log)
                skipped += 1
                continue

            session.add(log)
            await session.flush()
            try:
                await notification_adapters.deliver(
                    row, config, candidate.message
                )
            except notification_adapters.NotificationNotConfiguredError:
                log.status = NotificationStatus.FAILED
                log.detail = "Channel is not configured."
                failed += 1
            except notification_adapters.NotificationDeliveryError:
                log.status = NotificationStatus.FAILED
                log.detail = "Delivery failed."
                failed += 1
            except Exception:
                log.status = NotificationStatus.FAILED
                log.detail = "Delivery error."
                failed += 1
            else:
                log.status = NotificationStatus.SENT
                log.detail = "Sent."
                sent += 1
                sent_today += 1

        await session.commit()

    return NotificationDispatchRead(
        users_checked=len(user_ids),
        sent=sent,
        skipped=skipped,
        failed=failed,
        deduplicated=deduplicated,
    )


async def send_test_notification(
    session: AsyncSession,
    user_id: int,
    config: Settings,
    *,
    now: datetime | None = None,
) -> NotificationLog:
    """Deliver a test message through the account's saved channel."""

    row = await get_notification_settings(session, user_id)
    destination = notification_adapters.effective_destination(row, config)
    if not destination:
        raise NotificationConfigError(
            "Set a destination before sending a test notification."
        )
    _validate_destination(row.channel, destination)
    if row.channel == NotificationChannel.TELEGRAM and not config.telegram_bot_token:
        raise NotificationConfigError("Telegram bot token is not configured.")

    timezone_name, _ = await settings_service.get_preferences(session, user_id)
    local_now = settings_service.account_local_now(timezone_name, now)
    log = NotificationLog(
        user_id=user_id,
        event_type=NotificationEventType.TEST,
        event_key=f"test:{uuid4().hex}",
        event_date=local_now.date(),
        status=NotificationStatus.PENDING,
        detail=None,
    )
    session.add(log)
    await session.flush()
    try:
        await notification_adapters.deliver(
            row,
            config,
            "This is a test notification from ATLAS.",
        )
    except notification_adapters.NotificationNotConfiguredError as exc:
        log.status = NotificationStatus.FAILED
        log.detail = "Channel is not configured."
        await session.commit()
        raise NotificationConfigError(
            "This notification channel is not configured."
        ) from exc
    except notification_adapters.NotificationDeliveryError as exc:
        log.status = NotificationStatus.FAILED
        log.detail = "Delivery failed."
        await session.commit()
        raise notification_adapters.NotificationDeliveryError(
            "Test notification could not be delivered."
        ) from exc
    log.status = NotificationStatus.SENT
    log.detail = "Test notification sent."
    await session.commit()
    await session.refresh(log)
    return log


async def run_notification_scheduler(config: Settings) -> None:
    """Periodically dispatch due reminders while the process is awake."""

    from app.db.session import get_sessionmaker

    while True:
        await asyncio.sleep(config.notification_scheduler_interval_seconds)
        try:
            async with get_sessionmaker()() as session:
                await dispatch_due_notifications(session, config)
        except asyncio.CancelledError:
            raise
        except Exception:
            # Never log tokens, destinations, or request details here.
            logger.error("Notification scheduler tick failed.")
