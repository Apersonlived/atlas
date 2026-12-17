"""Notification settings, triggers, deduplication, quiet hours, and logs."""

from collections.abc import Callable
from datetime import UTC, datetime, time, timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.schemas.plan import PlanItemInput, PlanUpsert
from app.services import notification_adapters
from app.services import notifications as notification_service
from app.services import plans as plan_service
from app.services.notifications import is_quiet_time

pytestmark = pytest.mark.anyio


def _day() -> Any:
    return datetime.now(UTC).date()


def _at(day: Any, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=UTC)


async def _configure(client: AsyncClient, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "enabled": True,
        "channel": "ntfy",
        "destination": "atlas-test-topic",
        "quiet_hours_enabled": False,
        "daily_cap": 5,
        "missing_plan_time": "23:00:00",
        "mit_not_started_time": "23:00:00",
        "due_today_time": "23:00:00",
        "close_out_time": "23:00:00",
    }
    payload.update(overrides)
    response = await client.patch("/api/settings/notifications", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def _patch_ntfy(
    monkeypatch: pytest.MonkeyPatch,
) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    async def fake_send_ntfy(
        destination: str,
        message: str,
        *,
        server: str,
        timeout: float,
    ) -> None:
        calls.append(
            {
                "destination": destination,
                "message": message,
                "server": server,
                "timeout": timeout,
            }
        )

    monkeypatch.setattr(notification_adapters, "send_ntfy", fake_send_ntfy)
    return calls


def _patch_telegram(
    monkeypatch: pytest.MonkeyPatch,
) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    async def fake_send_telegram(
        destination: str,
        message: str,
        *,
        bot_token: str | None,
        timeout: float,
    ) -> None:
        calls.append(
            {
                "destination": destination,
                "message": message,
                "bot_token": bot_token,
                "timeout": timeout,
            }
        )

    monkeypatch.setattr(
        notification_adapters, "send_telegram", fake_send_telegram
    )
    return calls


async def test_notification_settings_defaults_and_validation(
    user_client: AsyncClient,
) -> None:
    defaults = await user_client.get("/api/settings/notifications")
    assert defaults.status_code == 200
    assert defaults.json() == {
        "enabled": False,
        "channel": "ntfy",
        "destination": None,
        "quiet_hours_enabled": True,
        "quiet_start": "22:00:00",
        "quiet_end": "07:00:00",
        "daily_cap": 5,
        "missing_plan_time": "09:00:00",
        "mit_not_started_time": "11:00:00",
        "due_today_time": "09:00:00",
        "close_out_time": "19:00:00",
    }

    no_destination = await user_client.patch(
        "/api/settings/notifications", json={"enabled": True}
    )
    assert no_destination.status_code == 422
    assert no_destination.json()["detail"] == (
        "Set a destination before enabling notifications."
    )

    invalid_topic = await user_client.patch(
        "/api/settings/notifications",
        json={"enabled": True, "destination": "bad topic!"},
    )
    assert invalid_topic.status_code == 422
    assert invalid_topic.json()["detail"] == (
        "ntfy topics use letters, numbers, hyphens, and underscores."
    )

    same_quiet = await user_client.patch(
        "/api/settings/notifications",
        json={
            "quiet_hours_enabled": True,
            "quiet_start": "22:00:00",
            "quiet_end": "22:00:00",
        },
    )
    assert same_quiet.status_code == 422
    assert same_quiet.json()["detail"] == (
        "Quiet hours start and end must differ."
    )

    assert (
        await user_client.patch(
            "/api/settings/notifications", json={"daily_cap": 0}
        )
    ).status_code == 422
    assert (
        await user_client.patch(
            "/api/settings/notifications", json={"daily_cap": 51}
        )
    ).status_code == 422
    assert (
        await user_client.patch(
            "/api/settings/notifications", json={"channel": "email"}
        )
    ).status_code == 422
    assert (
        await user_client.patch(
            "/api/settings/notifications", json={"enabled": None}
        )
    ).status_code == 422
    assert (
        await user_client.patch(
            "/api/settings/notifications",
            json={"missing_plan_time": None},
        )
    ).status_code == 422
    assert (
        await user_client.patch(
            "/api/settings/notifications",
            json={"due_today_time": "not-a-time"},
        )
    ).status_code == 422

    saved = await user_client.patch(
        "/api/settings/notifications",
        json={
            "enabled": True,
            "destination": "  Atlas_Test-1  ",
            "quiet_hours_enabled": False,
            "daily_cap": 3,
            "missing_plan_time": "08:30:00",
        },
    )
    assert saved.status_code == 200
    body = saved.json()
    assert body["enabled"] is True
    assert body["destination"] == "Atlas_Test-1"
    assert body["quiet_hours_enabled"] is False
    assert body["daily_cap"] == 3
    assert body["missing_plan_time"] == "08:30:00"

    telegram = await user_client.patch(
        "/api/settings/notifications",
        json={"channel": "telegram", "destination": "@atlas_test"},
    )
    assert telegram.status_code == 200
    assert telegram.json()["channel"] == "telegram"
    assert telegram.json()["destination"] == "@atlas_test"

    bad_telegram = await user_client.patch(
        "/api/settings/notifications",
        json={"destination": "atlas-test-topic"},
    )
    assert bad_telegram.status_code == 422
    assert bad_telegram.json()["detail"] == (
        "Telegram chat ids are numeric or start with @."
    )

    cleared = await user_client.patch(
        "/api/settings/notifications",
        json={"enabled": False, "destination": "   "},
    )
    assert cleared.status_code == 200
    assert cleared.json()["destination"] is None
    assert cleared.json()["enabled"] is False

    fetched = await user_client.get("/api/settings/notifications")
    assert fetched.status_code == 200
    assert fetched.json()["channel"] == "telegram"
    assert fetched.json()["destination"] is None


async def test_quiet_time_window_helper() -> None:
    assert is_quiet_time(time(23, 0), time(22, 0), time(7, 0)) is True
    assert is_quiet_time(time(6, 59), time(22, 0), time(7, 0)) is True
    assert is_quiet_time(time(7, 0), time(22, 0), time(7, 0)) is False
    assert is_quiet_time(time(12, 0), time(22, 0), time(7, 0)) is False
    assert is_quiet_time(time(12, 0), time(12, 0), time(14, 0)) is True
    assert is_quiet_time(time(14, 0), time(12, 0), time(14, 0)) is False
    assert is_quiet_time(time(9, 0), time(9, 0), time(9, 0)) is False


async def test_missing_plan_trigger_delivers_once_per_day(
    user_client: AsyncClient,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    await _configure(user_client, missing_plan_time="09:00:00")
    calls = _patch_ntfy(monkeypatch)
    config = app.state.settings

    first = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 9, 5)
    )
    assert first.users_checked == 1
    assert first.sent == 1
    assert first.skipped == 0
    assert first.failed == 0
    assert first.deduplicated == 0
    assert len(calls) == 1
    assert calls[0]["destination"] == "atlas-test-topic"
    assert calls[0]["server"] == "https://ntfy.test"
    assert calls[0]["timeout"] == 1
    assert calls[0]["message"] == (
        "No daily plan yet. Take a minute to shape today in ATLAS."
    )

    logs = (await user_client.get("/api/notifications/log")).json()
    assert len(logs) == 1
    assert logs[0]["event_type"] == "missing_plan"
    assert logs[0]["event_key"] == "system:missing_plan"
    assert logs[0]["event_date"] == day.isoformat()
    assert logs[0]["status"] == "sent"
    assert logs[0]["detail"] == "Sent."

    second = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 9, 10)
    )
    assert second.sent == 0
    assert second.deduplicated == 1
    assert len(calls) == 1

    next_day = day + timedelta(days=1)
    third = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(next_day, 9, 5)
    )
    assert third.sent == 1
    assert third.deduplicated == 0
    assert len(calls) == 2
    logs = (await user_client.get("/api/notifications/log")).json()
    assert len(logs) == 2
    assert {row["event_date"] for row in logs} == {
        day.isoformat(),
        next_day.isoformat(),
    }


async def test_mit_not_started_trigger_respects_status_and_rest_days(
    user_client: AsyncClient,
    user: User,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    task = (
        await user_client.post(
            "/api/tasks", json={"title": "Private important title"}
        )
    ).json()
    await plan_service.upsert_plan(
        db_session,
        user.id,
        day,
        PlanUpsert(
            items=[PlanItemInput(task_id=task["id"], is_mit=True)]
        ),
        today=day,
    )
    await _configure(
        user_client,
        mit_not_started_time="11:00:00",
        quiet_hours_enabled=False,
    )
    calls = _patch_ntfy(monkeypatch)
    config = app.state.settings

    started = await user_client.patch(
        f"/api/tasks/{task['id']}", json={"status": "In Progress"}
    )
    assert started.status_code == 200
    not_yet = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 11, 5)
    )
    assert not_yet.sent == 0
    assert calls == []

    reopened = await user_client.patch(
        f"/api/tasks/{task['id']}", json={"status": "Todo"}
    )
    assert reopened.status_code == 200
    sent = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 11, 5)
    )
    assert sent.sent == 1
    assert len(calls) == 1
    assert calls[0]["message"] == (
        "Your most important task for today has not been started yet."
    )
    assert "Private important title" not in calls[0]["message"]

    logs = (await user_client.get("/api/notifications/log")).json()
    assert logs[0]["event_type"] == "mit_not_started"
    assert logs[0]["event_key"] == "system:mit_not_started"


async def test_mit_not_started_trigger_skips_rest_days(
    user_client: AsyncClient,
    user: User,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    await plan_service.upsert_plan(
        db_session,
        user.id,
        day,
        PlanUpsert(items=[], is_rest_day=True),
        today=day,
    )
    await _configure(
        user_client,
        mit_not_started_time="11:00:00",
        quiet_hours_enabled=False,
    )
    calls = _patch_ntfy(monkeypatch)

    result = await notification_service.dispatch_due_notifications(
        db_session, app.state.settings, now=_at(day, 11, 5)
    )
    assert result.sent == 0
    assert result.skipped == 0
    assert calls == []


async def test_due_today_trigger_reports_only_generic_open_count(
    user_client: AsyncClient,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    await user_client.post(
        "/api/tasks",
        json={
            "title": "Call the private dentist",
            "due_date": day.isoformat(),
        },
    )
    await user_client.post(
        "/api/tasks",
        json={
            "title": "Private completed item",
            "due_date": day.isoformat(),
            "status": "Completed",
        },
    )
    await _configure(user_client, due_today_time="09:00:00")
    calls = _patch_ntfy(monkeypatch)

    result = await notification_service.dispatch_due_notifications(
        db_session, app.state.settings, now=_at(day, 9, 5)
    )
    assert result.sent == 1
    assert len(calls) == 1
    assert calls[0]["message"] == "1 open task due today."
    assert "dentist" not in calls[0]["message"].lower()
    logs = (await user_client.get("/api/notifications/log")).json()
    assert logs[0]["event_type"] == "due_today"
    assert logs[0]["event_key"] == "system:due_today"


async def test_due_today_plural_count(
    user_client: AsyncClient,
    user: User,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    for title in ("Open one", "Open two"):
        await user_client.post(
            "/api/tasks",
            json={"title": title, "due_date": day.isoformat()},
        )
    await user_client.post(
        "/api/tasks",
        json={
            "title": "Finished item",
            "due_date": day.isoformat(),
            "status": "Completed",
        },
    )
    await _configure(user_client, due_today_time="09:00:00")
    calls = _patch_ntfy(monkeypatch)

    result = await notification_service.dispatch_due_notifications(
        db_session, app.state.settings, now=_at(day, 9, 5)
    )
    assert result.sent == 1
    assert calls[0]["message"] == "2 open tasks due today."


async def test_close_out_trigger_only_when_work_is_unfinished(
    user_client: AsyncClient,
    user: User,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    completed = (
        await user_client.post(
            "/api/tasks",
            json={"title": "Finished planned task", "status": "Completed"},
        )
    ).json()
    await plan_service.upsert_plan(
        db_session,
        user.id,
        day,
        PlanUpsert(
            items=[
                PlanItemInput(
                    task_id=completed["id"],
                    planned_minutes=20,
                    is_mit=True,
                )
            ]
        ),
        today=day,
    )
    await _configure(user_client, close_out_time="19:00:00")
    calls = _patch_ntfy(monkeypatch)
    config = app.state.settings

    done = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 19, 5)
    )
    assert done.sent == 0
    assert calls == []

    await user_client.post(
        "/api/tasks",
        json={
            "title": "Still due today",
            "due_date": day.isoformat(),
        },
    )
    sent = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 19, 5)
    )
    assert sent.sent == 1
    assert len(calls) == 1
    assert calls[0]["message"] == (
        "Time to close out today. Review what is unfinished in ATLAS."
    )
    logs = (await user_client.get("/api/notifications/log")).json()
    assert logs[0]["event_type"] == "close_out"
    assert logs[0]["event_key"] == "system:close_out"


async def test_task_reminder_is_due_at_time_generic_and_deduped(
    user_client: AsyncClient,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    task = (
        await user_client.post(
            "/api/tasks",
            json={
                "title": "Very private reminder task",
                "reminder_enabled": True,
                "reminder_at": _at(day, 10, 0).isoformat(),
            },
        )
    ).json()
    assert task["reminder_enabled"] is True
    completed = (
        await user_client.post(
            "/api/tasks",
            json={
                "title": "Completed reminder",
                "status": "Completed",
                "reminder_enabled": True,
                "reminder_at": _at(day, 9, 30).isoformat(),
            },
        )
    ).json()
    assert completed["reminder_enabled"] is True
    await _configure(user_client, quiet_hours_enabled=False)
    calls = _patch_ntfy(monkeypatch)
    config = app.state.settings

    early = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 9, 59)
    )
    assert early.sent == 0
    assert calls == []

    due = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 10, 0)
    )
    assert due.sent == 1
    assert len(calls) == 1
    assert calls[0]["message"] == (
        "A task reminder is due. Open ATLAS to review it."
    )
    assert "private" not in calls[0]["message"].lower()
    logs = (await user_client.get("/api/notifications/log")).json()
    assert len(logs) == 1
    assert logs[0]["event_type"] == "task_reminder"
    assert logs[0]["event_key"] == f"task:{task['id']}:reminder"

    again = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 10, 1)
    )
    assert again.sent == 0
    assert again.deduplicated == 1
    assert len(calls) == 1


async def test_quiet_hours_skips_delivery_and_records_skip(
    user_client: AsyncClient,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    await _configure(
        user_client,
        quiet_hours_enabled=True,
        quiet_start="22:00:00",
        quiet_end="07:00:00",
        missing_plan_time="22:30:00",
    )
    calls = _patch_ntfy(monkeypatch)
    config = app.state.settings

    result = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 22, 30)
    )
    assert result.sent == 0
    assert result.skipped == 1
    assert calls == []
    logs = (await user_client.get("/api/notifications/log")).json()
    assert logs[0]["event_type"] == "missing_plan"
    assert logs[0]["status"] == "skipped"
    assert logs[0]["detail"] == "Quiet hours."

    again = await notification_service.dispatch_due_notifications(
        db_session, config, now=_at(day, 22, 45)
    )
    assert again.sent == 0
    assert again.skipped == 0
    assert again.deduplicated == 1
    assert calls == []


async def test_daily_cap_limits_deliveries(
    user_client: AsyncClient,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    await user_client.post(
        "/api/tasks",
        json={
            "title": "Due today under cap",
            "due_date": day.isoformat(),
        },
    )
    await _configure(
        user_client,
        daily_cap=1,
        missing_plan_time="09:00:00",
        due_today_time="09:00:00",
    )
    calls = _patch_ntfy(monkeypatch)

    result = await notification_service.dispatch_due_notifications(
        db_session, app.state.settings, now=_at(day, 9, 5)
    )
    assert result.sent == 1
    assert result.skipped == 1
    assert len(calls) == 1
    logs = {
        row["event_type"]: row
        for row in (await user_client.get("/api/notifications/log")).json()
    }
    assert logs["missing_plan"]["status"] == "sent"
    assert logs["due_today"]["status"] == "skipped"
    assert logs["due_today"]["detail"] == "Daily cap reached."

    again = await notification_service.dispatch_due_notifications(
        db_session, app.state.settings, now=_at(day, 9, 10)
    )
    assert again.sent == 0
    assert again.skipped == 0
    assert again.deduplicated == 2
    assert len(calls) == 1


async def test_delivery_failure_is_logged(
    user_client: AsyncClient,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    await _configure(user_client, missing_plan_time="09:00:00")

    async def failing_send_ntfy(
        destination: str,
        message: str,
        *,
        server: str,
        timeout: float,
    ) -> None:
        raise notification_adapters.NotificationDeliveryError("down")

    monkeypatch.setattr(
        notification_adapters, "send_ntfy", failing_send_ntfy
    )

    result = await notification_service.dispatch_due_notifications(
        db_session, app.state.settings, now=_at(day, 9, 5)
    )
    assert result.sent == 0
    assert result.failed == 1
    logs = (await user_client.get("/api/notifications/log")).json()
    assert logs[0]["status"] == "failed"
    assert logs[0]["detail"] == "Delivery failed."


async def test_telegram_channel_routes_to_adapter(
    user_client: AsyncClient,
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    await _configure(
        user_client,
        channel="telegram",
        destination="@atlas_test",
        missing_plan_time="09:00:00",
    )
    ntfy_calls = _patch_ntfy(monkeypatch)
    telegram_calls = _patch_telegram(monkeypatch)

    result = await notification_service.dispatch_due_notifications(
        db_session, app.state.settings, now=_at(day, 9, 5)
    )
    assert result.sent == 1
    assert ntfy_calls == []
    assert len(telegram_calls) == 1
    assert telegram_calls[0]["destination"] == "@atlas_test"
    assert telegram_calls[0]["bot_token"] is None
    assert telegram_calls[0]["message"] == (
        "No daily plan yet. Take a minute to shape today in ATLAS."
    )


async def test_test_notification_route_delivers_generic_message(
    user_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await user_client.patch(
        "/api/settings/notifications",
        json={"destination": "atlas-test-topic"},
    )
    calls = _patch_ntfy(monkeypatch)

    response = await user_client.post("/api/notifications/test")
    assert response.status_code == 200
    assert response.json() == {
        "status": "sent",
        "detail": "Test notification sent.",
    }
    assert len(calls) == 1
    assert calls[0]["message"] == (
        "This is a test notification from ATLAS."
    )
    logs = (await user_client.get("/api/notifications/log")).json()
    assert len(logs) == 1
    assert logs[0]["event_type"] == "test"
    assert logs[0]["event_key"].startswith("test:")
    assert logs[0]["status"] == "sent"
    assert logs[0]["detail"] == "Test notification sent."


async def test_test_notification_errors(
    user_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    no_destination = await user_client.post("/api/notifications/test")
    assert no_destination.status_code == 422
    assert no_destination.json()["detail"] == (
        "Set a destination before sending a test notification."
    )

    telegram = await user_client.patch(
        "/api/settings/notifications",
        json={"channel": "telegram", "destination": "@atlas_test"},
    )
    assert telegram.status_code == 200
    missing_token = await user_client.post("/api/notifications/test")
    assert missing_token.status_code == 422
    assert missing_token.json()["detail"] == (
        "Telegram bot token is not configured."
    )

    ntfy = await user_client.patch(
        "/api/settings/notifications",
        json={"channel": "ntfy", "destination": "atlas-test-topic"},
    )
    assert ntfy.status_code == 200

    async def failing_send_ntfy(
        destination: str,
        message: str,
        *,
        server: str,
        timeout: float,
    ) -> None:
        raise notification_adapters.NotificationDeliveryError("down")

    monkeypatch.setattr(
        notification_adapters, "send_ntfy", failing_send_ntfy
    )
    failed = await user_client.post("/api/notifications/test")
    assert failed.status_code == 502
    assert failed.json()["detail"] == (
        "Test notification could not be delivered."
    )
    logs = (await user_client.get("/api/notifications/log")).json()
    assert logs[0]["status"] == "failed"
    assert logs[0]["detail"] == "Delivery failed."


async def test_dispatch_endpoint_requires_secret(
    api_client: AsyncClient,
    app: FastAPI,
) -> None:
    no_secret = await api_client.post("/api/notifications/dispatch")
    assert no_secret.status_code == 403
    assert no_secret.json()["detail"] == "Invalid dispatch secret."

    wrong = await api_client.post(
        "/api/notifications/dispatch",
        headers={"X-Dispatch-Secret": "wrong-secret"},
    )
    assert wrong.status_code == 403
    assert wrong.json()["detail"] == "Invalid dispatch secret."

    allowed = await api_client.post(
        "/api/notifications/dispatch",
        headers={
            "X-Dispatch-Secret": app.state.settings.notification_dispatch_secret
            or ""
        },
    )
    assert allowed.status_code == 200
    assert allowed.json() == {
        "users_checked": 0,
        "sent": 0,
        "skipped": 0,
        "failed": 0,
        "deduplicated": 0,
    }


async def test_notification_routes_require_a_session(
    api_client: AsyncClient,
) -> None:
    assert (await api_client.get("/api/notifications/log")).status_code == 401
    assert (
        await api_client.post("/api/notifications/test")
    ).status_code == 401
    assert (
        await api_client.get("/api/settings/notifications")
    ).status_code == 401
    assert (
        await api_client.patch(
            "/api/settings/notifications",
            json={"destination": "topic"},
        )
    ).status_code == 401


async def test_notifications_and_settings_are_account_scoped(
    user_client: AsyncClient,
    user: User,
    other_user: User,
    set_user: Callable[[User], None],
    db_session: AsyncSession,
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = _day()
    await _configure(user_client, missing_plan_time="09:00:00")
    calls = _patch_ntfy(monkeypatch)
    sent = await notification_service.dispatch_due_notifications(
        db_session, app.state.settings, now=_at(day, 9, 5)
    )
    assert sent.sent == 1
    assert len(calls) == 1

    set_user(other_user)
    other_defaults = await user_client.get("/api/settings/notifications")
    assert other_defaults.status_code == 200
    assert other_defaults.json()["enabled"] is False
    assert other_defaults.json()["destination"] is None
    assert (
        await user_client.get("/api/notifications/log")
    ).json() == []
    other_patch = await user_client.patch(
        "/api/settings/notifications",
        json={"destination": "other-topic"},
    )
    assert other_patch.status_code == 200
    assert (
        await user_client.get("/api/notifications/log")
    ).json() == []

    set_user(user)
    first_settings = await user_client.get("/api/settings/notifications")
    assert first_settings.status_code == 200
    assert first_settings.json()["destination"] == "atlas-test-topic"
    logs = (await user_client.get("/api/notifications/log")).json()
    assert len(logs) == 1
    assert logs[0]["event_type"] == "missing_plan"
