"""Account timezone and week-start preference tests."""

from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import FocusSession, User
from app.models.enums import FocusSessionStatus
from app.services import review as review_service
from app.services import settings as settings_service

pytestmark = pytest.mark.anyio


async def test_commitment_preferences_validate_and_persist(
    user_client: AsyncClient,
) -> None:
    updated = await user_client.patch(
        "/api/settings/commitment",
        json={
            "timezone": "  America/New_York  ",
            "week_start": 6,
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["timezone"] == "America/New_York"
    assert body["week_start"] == 6
    assert body["active_project_limit"] == 3
    assert body["daily_capacity_minutes"] == 180
    assert body["momentum_enabled"] is False

    fetched = await user_client.get("/api/settings/commitment")
    assert fetched.status_code == 200
    assert fetched.json()["timezone"] == "America/New_York"
    assert fetched.json()["week_start"] == 6

    for payload in (
        {"timezone": "Mars/Olympus"},
        {"timezone": ""},
        {"timezone": "A" * 65},
        {"timezone": None},
        {"week_start": -1},
        {"week_start": 7},
        {"week_start": None},
    ):
        response = await user_client.patch(
            "/api/settings/commitment", json=payload
        )
        assert response.status_code == 422, payload

    unchanged = await user_client.get("/api/settings/commitment")
    assert unchanged.json()["timezone"] == "America/New_York"
    assert unchanged.json()["week_start"] == 6


async def test_weekly_summary_uses_preferred_week_start(
    user_client: AsyncClient,
    user: User,
    db_session: AsyncSession,
) -> None:
    updated = await user_client.patch(
        "/api/settings/commitment", json={"week_start": 6}
    )
    assert updated.status_code == 200

    utc_today = datetime.now(UTC).date()
    expected_start = utc_today - timedelta(
        days=(utc_today.weekday() - 6) % 7
    )
    route_response = await user_client.get("/api/reflections/weekly")
    assert route_response.status_code == 200
    assert route_response.json()["week_start"] == expected_start.isoformat()
    assert (
        route_response.json()["week_end"]
        == (expected_start + timedelta(days=6)).isoformat()
    )

    fixed = await review_service.build_weekly_summary(
        db_session, user.id, today=date(2026, 1, 7)
    )
    assert fixed.week_start == date(2026, 1, 4)
    assert fixed.week_end == date(2026, 1, 10)


async def test_weekly_summary_uses_account_timezone_boundaries(
    user_client: AsyncClient,
    user: User,
    db_session: AsyncSession,
) -> None:
    updated = await user_client.patch(
        "/api/settings/commitment",
        json={"timezone": "America/New_York", "week_start": 0},
    )
    assert updated.status_code == 200

    def session(
        title: str, started: datetime, ended: datetime
    ) -> FocusSession:
        return FocusSession(
            user_id=user.id,
            task_title=title,
            planned_minutes=10,
            status=FocusSessionStatus.COMPLETED,
            started_at=started,
            ended_at=ended,
            actual_seconds=900,
        )

    db_session.add_all(
        [
            # Sunday Jan 4, 23:00 EST: before the week starting Monday Jan 5.
            session(
                "Sunday before",
                datetime(2026, 1, 5, 4, 0, tzinfo=UTC),
                datetime(2026, 1, 5, 4, 15, tzinfo=UTC),
            ),
            # Monday Jan 5, 00:30 EST: inside the week.
            session(
                "Monday inside",
                datetime(2026, 1, 5, 5, 30, tzinfo=UTC),
                datetime(2026, 1, 5, 5, 45, tzinfo=UTC),
            ),
            # Sunday Jan 11, 23:00 EST: still inside the same week.
            session(
                "Sunday inside",
                datetime(2026, 1, 12, 4, 0, tzinfo=UTC),
                datetime(2026, 1, 12, 4, 15, tzinfo=UTC),
            ),
            # Monday Jan 12, 01:00 EST: after the week.
            session(
                "Monday after",
                datetime(2026, 1, 12, 6, 0, tzinfo=UTC),
                datetime(2026, 1, 12, 6, 15, tzinfo=UTC),
            ),
        ]
    )
    await db_session.commit()

    summary = await review_service.build_weekly_summary(
        db_session,
        user.id,
        week_start=date(2026, 1, 5),
        today=date(2026, 1, 5),
    )
    assert summary.week_start == date(2026, 1, 5)
    assert summary.week_end == date(2026, 1, 11)
    assert summary.focus.completed_sessions == 2
    assert summary.focus.planned_minutes == 20
    assert summary.focus.actual_minutes == 30
    assert {
        row.task_title for row in summary.task_time
    } == {"Monday inside", "Sunday inside"}


async def test_account_timezone_helpers() -> None:
    instant = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    assert settings_service.account_today(
        "Pacific/Kiritimati", instant
    ) == date(2026, 1, 2)
    assert settings_service.account_today(
        "America/Los_Angeles", instant
    ) == date(2026, 1, 1)
    assert settings_service.resolve_timezone("Not/AZone").key == "UTC"
    local = settings_service.account_local_now(
        "America/New_York", datetime(2026, 1, 5, 4, 0, tzinfo=UTC)
    )
    assert local.date() == date(2026, 1, 4)
    assert local.hour == 23
    assert local.tzinfo is not None


async def test_preferences_are_account_scoped(
    user_client: AsyncClient,
    other_user: User,
    set_user: Any,
) -> None:
    updated = await user_client.patch(
        "/api/settings/commitment",
        json={"timezone": "Europe/Berlin", "week_start": 1},
    )
    assert updated.status_code == 200

    set_user(other_user)
    other = await user_client.get("/api/settings/commitment")
    assert other.status_code == 200
    assert other.json()["timezone"] == "UTC"
    assert other.json()["week_start"] == 0
