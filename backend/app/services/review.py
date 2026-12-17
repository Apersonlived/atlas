"""Deterministic weekly progress summary and recurring obstacles."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    DailyPlan,
    FocusSession,
    Reflection,
    Task,
)
from app.models.enums import (
    FocusInterruptionCategory,
    FocusSessionStatus,
    TaskStatus,
)
from app.schemas.reflection import (
    InterruptionBreakdown,
    RecurringItem,
    RecurringObstacles,
    TaskTimeSummary,
    WeeklyFocusSummary,
    WeeklySummaryRead,
    WeeklyTaskSummary,
)
from app.services import settings as settings_service

CATEGORY_ORDER = list(FocusInterruptionCategory)
RECURRING_LIMIT = 5


class FutureWeekError(Exception):
    """Raised when the requested week starts after today."""


def _day_start(day: date, timezone: ZoneInfo) -> datetime:
    return datetime.combine(day, time.min, tzinfo=timezone).astimezone(UTC)


def _to_minutes(seconds: int) -> int:
    return int(round(seconds / 60))


def _extract_lines(text: str | None) -> list[tuple[str, str]]:
    """Return unique normalized lines as `(key, display)` for one reflection."""

    if not text:
        return []
    seen: set[str] = set()
    lines: list[tuple[str, str]] = []
    for raw in text.splitlines():
        display = " ".join(raw.split()).lstrip("-*• ").rstrip(" .,;")
        if not display:
            continue
        key = display.casefold()
        if len(key) < 3 or key in seen:
            continue
        seen.add(key)
        lines.append((key, display))
    return lines


def _recurring_items(
    reflections: list[Reflection], field: str
) -> list[RecurringItem]:
    counts: dict[str, int] = {}
    labels: dict[str, str] = {}
    for reflection in reflections:
        for key, display in _extract_lines(getattr(reflection, field)):
            counts[key] = counts.get(key, 0) + 1
            labels.setdefault(key, display)
    recurring = [
        RecurringItem(text=labels[key], count=count)
        for key, count in counts.items()
        if count >= 2
    ]
    recurring.sort(key=lambda item: (-item.count, item.text.casefold()))
    return recurring[:RECURRING_LIMIT]


@dataclass
class _TaskGroup:
    task_id: int | None
    task_title: str
    session_count: int = 0
    planned_minutes: int = 0
    actual_seconds: int = 0
    interruption_count: int = 0


def _interruption_leader(
    sessions: list[FocusSession],
) -> tuple[str, int] | None:
    counts: dict[str, tuple[int, str]] = {}
    for row in sessions:
        count = len(row.interruptions)
        if not count:
            continue
        key = row.task_title.casefold()
        total, label = counts.get(key, (0, row.task_title))
        counts[key] = (total + count, label)
    if not counts:
        return None
    top_key = min(counts, key=lambda key: (-counts[key][0], key))
    total, label = counts[top_key]
    return label, total


def _insights(
    *,
    completed: list[FocusSession],
    all_sessions: list[FocusSession],
    interruptions_total: int,
    breakdown: InterruptionBreakdown,
    recurring: RecurringObstacles,
    has_other_activity: bool,
) -> list[str]:
    insights: list[str] = []

    planned_sessions = [
        row for row in completed if row.planned_minutes is not None
    ]
    if planned_sessions:
        planned = sum(row.planned_minutes or 0 for row in planned_sessions)
        actual = _to_minutes(
            sum(row.actual_seconds or 0 for row in planned_sessions)
        )
        avg_planned = int(round(planned / len(planned_sessions)))
        avg_actual = int(round(actual / len(planned_sessions)))
        insights.append(
            f"Across {len(planned_sessions)} planned session"
            f"{'s' if len(planned_sessions) != 1 else ''}, focus averaged "
            f"{avg_actual} min against {avg_planned} min planned."
        )

    if interruptions_total > 0:
        category_counts = {
            "internal": breakdown.internal,
            "external": breakdown.external,
            "break": breakdown.break_,
            "other": breakdown.other,
        }
        top_category = max(
            CATEGORY_ORDER,
            key=lambda category: (
                category_counts[category.value],
                -CATEGORY_ORDER.index(category),
            ),
        )
        top_count = category_counts[top_category.value]
        labels = {
            "internal": "internal distractions",
            "external": "external interruptions",
            "break": "breaks",
            "other": "other interruptions",
        }
        insights.append(
            f"Most interruptions were {labels[top_category.value]} "
            f"({top_count} of {interruptions_total})."
        )

    leader = _interruption_leader(all_sessions)
    if leader is not None:
        title, count = leader
        insights.append(
            f'"{title}" collected the most interruptions ({count}).'
        )

    if recurring.blockers:
        first = recurring.blockers[0]
        insights.append(
            f"Recurring blocker: \"{first.text}\" appeared in "
            f"{first.count} reflections."
        )
    if recurring.distractions:
        first = recurring.distractions[0]
        insights.append(
            f"Recurring distraction: \"{first.text}\" appeared in "
            f"{first.count} reflections."
        )

    if not insights:
        if has_other_activity:
            return [
                "No focus sessions or recurring obstacles this week yet."
            ]
        return ["Nothing logged for this week yet."]
    return insights


async def build_weekly_summary(
    session: AsyncSession,
    user_id: int,
    *,
    week_start: date | None = None,
    today: date | None = None,
) -> WeeklySummaryRead:
    """Aggregate one account's week using its timezone and week start."""

    timezone_name, preferred_week_start = await settings_service.get_preferences(
        session, user_id
    )
    timezone = settings_service.resolve_timezone(timezone_name)
    current_day = today or settings_service.account_today(timezone_name)
    if week_start is None:
        offset = (current_day.weekday() - preferred_week_start) % 7
        week_start = current_day - timedelta(days=offset)
    elif week_start > current_day:
        raise FutureWeekError

    week_end = week_start + timedelta(days=6)
    start_dt = _day_start(week_start, timezone)
    end_dt = _day_start(week_end + timedelta(days=1), timezone)

    sessions = list(
        (
            await session.scalars(
                select(FocusSession)
                .options(selectinload(FocusSession.interruptions))
                .where(
                    FocusSession.user_id == user_id,
                    FocusSession.started_at >= start_dt,
                    FocusSession.started_at < end_dt,
                )
                .order_by(FocusSession.started_at, FocusSession.id)
            )
        ).all()
    )
    completed = [
        row for row in sessions if row.status == FocusSessionStatus.COMPLETED
    ]
    abandoned = [
        row for row in sessions if row.status == FocusSessionStatus.ABANDONED
    ]

    planned_minutes = sum(
        row.planned_minutes or 0 for row in completed
    )
    actual_minutes = _to_minutes(
        sum(row.actual_seconds or 0 for row in completed)
    )

    category_counts = {category: 0 for category in CATEGORY_ORDER}
    interruptions_total = 0
    for row in sessions:
        for interruption in row.interruptions:
            category_counts[interruption.category] += 1
            interruptions_total += 1
    breakdown = InterruptionBreakdown(
        internal=category_counts[FocusInterruptionCategory.INTERNAL],
        external=category_counts[FocusInterruptionCategory.EXTERNAL],
        other=category_counts[FocusInterruptionCategory.OTHER],
        **{"break": category_counts[FocusInterruptionCategory.BREAK]},
    )

    tasks_completed = int(
        await session.scalar(
            select(func.count(Task.id)).where(
                Task.user_id == user_id,
                Task.status == TaskStatus.COMPLETED,
                Task.completed_at >= start_dt,
                Task.completed_at < end_dt,
            )
        )
        or 0
    )

    plans = list(
        (
            await session.scalars(
                select(DailyPlan)
                .options(selectinload(DailyPlan.items))
                .where(
                    DailyPlan.user_id == user_id,
                    DailyPlan.plan_date >= week_start,
                    DailyPlan.plan_date <= week_end,
                )
                .order_by(DailyPlan.plan_date)
                .execution_options(populate_existing=True)
            )
        ).all()
    )

    item_task_ids = {
        item.task_id
        for plan in plans
        for item in plan.items
        if item.task_id is not None
    }
    completed_task_ids: set[int] = set()
    if item_task_ids:
        rows = (
            await session.execute(
                select(Task.id, Task.status).where(
                    Task.user_id == user_id, Task.id.in_(item_task_ids)
                )
            )
        ).all()
        completed_task_ids = {
            task_id
            for task_id, status in rows
            if status == TaskStatus.COMPLETED
        }

    days_planned = 0
    rest_days = 0
    planned_items = 0
    unfinished_items = 0
    mits_planned = 0
    mits_kept = 0
    for plan in plans:
        if plan.is_rest_day:
            rest_days += 1
            continue
        days_planned += 1
        planned_items += len(plan.items)
        for item in plan.items:
            if item.task_id is None or item.task_id not in completed_task_ids:
                unfinished_items += 1
            if item.is_mit:
                mits_planned += 1
                if item.task_id in completed_task_ids:
                    mits_kept += 1

    reflections = list(
        (
            await session.scalars(
                select(Reflection)
                .where(
                    Reflection.user_id == user_id,
                    Reflection.reflection_date >= week_start,
                    Reflection.reflection_date <= week_end,
                )
                .order_by(Reflection.reflection_date, Reflection.id)
            )
        ).all()
    )
    recurring = RecurringObstacles(
        blockers=_recurring_items(reflections, "blockers"),
        distractions=_recurring_items(reflections, "distractions"),
    )

    grouped: dict[tuple[object, ...], _TaskGroup] = {}
    for row in completed:
        if row.task_id is not None:
            key: tuple[object, ...] = ("task", row.task_id)
        else:
            key = ("deleted", row.task_title.casefold())
        group = grouped.get(key)
        if group is None:
            group = _TaskGroup(task_id=row.task_id, task_title=row.task_title)
            grouped[key] = group
        group.task_title = row.task_title
        group.session_count += 1
        group.planned_minutes += row.planned_minutes or 0
        group.actual_seconds += row.actual_seconds or 0
        group.interruption_count += len(row.interruptions)

    task_time = [
        TaskTimeSummary(
            task_id=group.task_id,
            task_title=group.task_title,
            session_count=group.session_count,
            planned_minutes=group.planned_minutes,
            actual_minutes=_to_minutes(group.actual_seconds),
            interruption_count=group.interruption_count,
        )
        for group in grouped.values()
    ]
    task_time.sort(
        key=lambda item: (
            -item.actual_minutes,
            -item.session_count,
            item.task_title.casefold(),
            item.task_id or 0,
        )
    )

    has_other_activity = bool(
        tasks_completed or plans or reflections or any(sessions)
    )
    insights = _insights(
        completed=completed,
        all_sessions=sessions,
        interruptions_total=interruptions_total,
        breakdown=breakdown,
        recurring=recurring,
        has_other_activity=has_other_activity,
    )

    return WeeklySummaryRead(
        week_start=week_start,
        week_end=week_end,
        focus=WeeklyFocusSummary(
            completed_sessions=len(completed),
            abandoned_sessions=len(abandoned),
            planned_minutes=planned_minutes,
            actual_minutes=actual_minutes,
            interruptions_total=interruptions_total,
            interruptions_by_category=breakdown,
        ),
        tasks=WeeklyTaskSummary(
            tasks_completed=tasks_completed,
            days_planned=days_planned,
            rest_days=rest_days,
            planned_items=planned_items,
            unfinished_items=unfinished_items,
            mits_planned=mits_planned,
            mits_kept=mits_kept,
        ),
        reflections_count=len(reflections),
        recurring_obstacles=recurring,
        task_time=task_time,
        insights=insights,
    )
