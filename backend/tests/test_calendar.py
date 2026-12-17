"""Calendar export, ICS feed, token lifecycle, and preview tests."""

import logging
from datetime import UTC, date, datetime, timedelta
from typing import Any, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CalendarFeed, Task, User
from app.main import _RedactSecretsFilter, _redact_text
from app.schemas.plan import PlanItemInput, PlanUpsert
from app.services import calendar as calendar_service
from app.services import plans as plan_service

pytestmark = pytest.mark.anyio


async def _task(client: AsyncClient, title: str, **fields: Any) -> dict[str, Any]:
    response = await client.post("/api/tasks", json={"title": title, **fields})
    assert response.status_code == 201, response.text
    return response.json()


def _unfold(body: str) -> str:
    return body.replace("\r\n ", "")


def _event_block(body: str, uid: str) -> str:
    blocks = body.split("BEGIN:VEVENT")
    for block in blocks[1:]:
        if f"UID:{uid}" in block:
            return block
    raise AssertionError(f"Missing event {uid}")


def _token_from_url(url: str) -> str:
    prefix = "/api/calendar/feed/"
    assert prefix in url
    token = url.split(prefix, 1)[1]
    assert token.endswith(".ics")
    return token[: -len(".ics")]


async def test_ics_export_is_deterministic_and_tracks_sequences(
    user_client: AsyncClient, user: User, db_session: AsyncSession
) -> None:
    today = datetime.now(UTC).date()
    tomorrow = today + timedelta(days=1)
    later = today + timedelta(days=10)

    first = await _task(
        user_client,
        "Review plan, notes; backslash \\ test",
        due_date=today.isoformat(),
        description="Line one\nLine two",
        estimated_minutes=45,
    )
    second = await _task(
        user_client,
        "Long task " + "x" * 150,
        due_date=tomorrow.isoformat(),
        estimated_minutes=30,
    )
    completed = await _task(
        user_client,
        "Completed due item",
        due_date=today.isoformat(),
        status="Completed",
    )
    no_due = await _task(user_client, "No due date")

    await plan_service.upsert_plan(
        db_session,
        user.id,
        today,
        PlanUpsert(
            items=[
                PlanItemInput(
                    task_id=first["id"],
                    planned_minutes=25,
                    is_mit=True,
                ),
                PlanItemInput(
                    task_id=second["id"], planned_minutes=45
                ),
            ]
        ),
        today=today,
    )

    response = await user_client.get("/api/calendar/export.ics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith(
        "text/calendar"
    )
    assert response.headers["content-disposition"] == (
        f'attachment; filename="atlas-calendar-{today.isoformat()}.ics"'
    )
    assert response.headers["cache-control"] == "no-store"
    body = response.text

    assert body.startswith("BEGIN:VCALENDAR\r\n")
    assert body.endswith("END:VCALENDAR\r\n")
    assert "\n" not in body.replace("\r\n", "")
    assert "\r" not in body.replace("\r\n", "")
    assert "VERSION:2.0\r\n" in body
    assert "PRODID:-//ATLAS//ATLAS Calendar//EN\r\n" in body
    assert "CALSCALE:GREGORIAN\r\n" in body
    assert "METHOD:PUBLISH\r\n" in body
    assert "X-WR-CALNAME:ATLAS\r\n" in body
    assert "X-PUBLISHED-TTL:PT1H\r\n" in body

    for line in body.split("\r\n"):
        assert len(line.encode("utf-8")) <= 75, line
    assert "\r\n " in body

    unfolded = _unfold(body)
    first_uid = f"atlas-{user.id}-task-{first['id']}-due@atlas.local"
    second_uid = f"atlas-{user.id}-task-{second['id']}-due@atlas.local"
    completed_uid = (
        f"atlas-{user.id}-task-{completed['id']}-due@atlas.local"
    )
    plan_uid = (
        f"atlas-{user.id}-plan-{today.isoformat()}@atlas.local"
    )
    assert f"UID:{first_uid}\r\n" in unfolded
    assert f"UID:{second_uid}\r\n" in unfolded
    assert f"UID:{completed_uid}\r\n" in unfolded
    assert f"UID:{plan_uid}\r\n" in unfolded
    assert f"atlas-{user.id}-task-{no_due['id']}" not in body
    assert f"atlas-{user.id}-task-{completed['id']}-due@atlas.local" in body
    assert later.isoformat() not in body

    first_block = _event_block(unfolded, first_uid)
    assert "SEQUENCE:0\r\n" in first_block
    assert (
        f"DTSTART;VALUE=DATE:{today.strftime('%Y%m%d')}\r\n"
        in first_block
    )
    assert (
        f"DTEND;VALUE=DATE:{tomorrow.strftime('%Y%m%d')}\r\n"
        in first_block
    )
    assert (
        "SUMMARY:Review plan\\, notes\\; backslash \\\\ test\r\n"
        in first_block
    )
    assert "DESCRIPTION:" in first_block
    assert "Status: Todo" in first_block
    assert "Priority: Medium" in first_block
    assert "Estimate: 45 min" in first_block
    assert "Notes: Line one" in first_block
    assert "TRANSP:TRANSPARENT" in first_block

    plan_block = _event_block(unfolded, plan_uid)
    assert "SUMMARY:Daily plan" in plan_block
    assert "MIT: Review plan" in plan_block
    assert "(25 min)" in plan_block
    assert "Long task" in plan_block
    assert "(45 min)" in plan_block

    repeated = await user_client.get("/api/calendar/export.ics")
    assert repeated.status_code == 200
    assert repeated.text == body

    toggle_due = await user_client.get(
        "/api/calendar/export.ics", params={"include_due": False}
    )
    assert toggle_due.status_code == 200
    assert f"UID:{first_uid}" not in toggle_due.text
    assert f"UID:{plan_uid}" in toggle_due.text
    toggle_plan = await user_client.get(
        "/api/calendar/export.ics", params={"include_planned": False}
    )
    assert toggle_plan.status_code == 200
    assert f"UID:{first_uid}" in toggle_plan.text
    assert f"UID:{plan_uid}" not in toggle_plan.text
    empty = await user_client.get(
        "/api/calendar/export.ics",
        params={"include_due": False, "include_planned": False},
    )
    assert empty.status_code == 200
    assert "BEGIN:VEVENT" not in empty.text

    updated = await user_client.patch(
        f"/api/tasks/{first['id']}",
        json={"title": "Updated title", "description": "Updated notes"},
    )
    assert updated.status_code == 200
    changed = await user_client.get("/api/calendar/export.ics")
    changed_unfolded = _unfold(changed.text)
    changed_block = _event_block(changed_unfolded, first_uid)
    assert f"UID:{first_uid}" in changed_unfolded
    assert "SEQUENCE:1\r\n" in changed_block
    assert "SUMMARY:Updated title\r\n" in changed_block
    assert "Notes: Updated notes" in changed_block
    assert "SEQUENCE:0\r\n" in _event_block(changed_unfolded, plan_uid)

    updated_again = await user_client.patch(
        f"/api/tasks/{first['id']}", json={"priority": "High"}
    )
    assert updated_again.status_code == 200
    changed_twice = await user_client.get("/api/calendar/export.ics")
    twice_block = _event_block(_unfold(changed_twice.text), first_uid)
    assert "SEQUENCE:2\r\n" in twice_block
    assert "Priority: High" in twice_block

    await plan_service.upsert_plan(
        db_session,
        user.id,
        today,
        PlanUpsert(
            items=[
                PlanItemInput(
                    task_id=first["id"],
                    planned_minutes=30,
                    is_mit=True,
                ),
                PlanItemInput(
                    task_id=second["id"], planned_minutes=45
                ),
            ]
        ),
        today=today,
    )
    changed_plan = await user_client.get("/api/calendar/export.ics")
    plan_changed_block = _event_block(
        _unfold(changed_plan.text), plan_uid
    )
    assert "SEQUENCE:1\r\n" in plan_changed_block
    assert "(30 min)" in plan_changed_block

    await plan_service.upsert_plan(
        db_session,
        user.id,
        today,
        PlanUpsert(
            items=[
                PlanItemInput(
                    task_id=first["id"],
                    planned_minutes=30,
                    is_mit=True,
                ),
                PlanItemInput(
                    task_id=second["id"], planned_minutes=45
                ),
            ]
        ),
        today=today,
    )
    unchanged_again = await user_client.get("/api/calendar/export.ics")
    assert "SEQUENCE:1\r\n" in _event_block(
        _unfold(unchanged_again.text), plan_uid
    )


async def test_feed_token_lifecycle_and_public_feed_headers(
    user_client: AsyncClient,
    user: User,
    db_session: AsyncSession,
) -> None:
    status = await user_client.get("/api/calendar/feed")
    assert status.status_code == 200
    assert status.json() == {
        "active": False,
        "url": None,
        "token_created_at": None,
    }
    assert status.headers["cache-control"] == "no-store"
    assert status.headers["referrer-policy"] == "no-referrer"

    rotate_inactive = await user_client.post("/api/calendar/feed/rotate")
    assert rotate_inactive.status_code == 409
    assert rotate_inactive.json()["detail"] == "Calendar feed is not active."
    assert (
        await user_client.delete("/api/calendar/feed")
    ).status_code == 204

    await _task(
        user_client,
        "Private task in feed",
        due_date=datetime.now(UTC).date().isoformat(),
    )

    created = await user_client.post("/api/calendar/feed")
    assert created.status_code == 201
    body = created.json()
    assert body["active"] is True
    assert body["token_created_at"] is not None
    url = body["url"]
    assert url is not None
    assert url.startswith("https://atlas.test/api/calendar/feed/")
    assert url.endswith(".ics")
    assert created.headers["cache-control"] == "no-store"
    token = _token_from_url(url)

    row = await db_session.scalar(
        select(CalendarFeed).where(CalendarFeed.user_id == user.id)
    )
    assert row is not None
    assert row.token_nonce is not None
    assert row.token_nonce != token
    assert token not in row.token_nonce
    assert len(row.token_nonce) >= 24

    repeated_status = await user_client.get("/api/calendar/feed")
    assert repeated_status.status_code == 200
    assert repeated_status.json()["url"] == url

    duplicate = await user_client.post("/api/calendar/feed")
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Calendar feed is already active."

    public = await user_client.get(
        f"/api/calendar/feed/{token}.ics"
    )
    assert public.status_code == 200
    assert public.headers["content-type"].startswith("text/calendar")
    assert public.headers["cache-control"] == "no-store"
    assert public.headers["referrer-policy"] == "no-referrer"
    assert public.headers["x-robots-tag"] == "noindex, nofollow"
    assert "Private task in feed" in public.text

    rotated = await user_client.post("/api/calendar/feed/rotate")
    assert rotated.status_code == 200
    new_url = rotated.json()["url"]
    assert new_url is not None
    assert new_url != url
    new_token = _token_from_url(new_url)
    assert (
        await user_client.get(f"/api/calendar/feed/{token}.ics")
    ).status_code == 404
    assert (
        await user_client.get(f"/api/calendar/feed/{new_token}.ics")
    ).status_code == 200
    status_after_rotate = await user_client.get("/api/calendar/feed")
    assert status_after_rotate.json()["url"] == new_url

    revoked = await user_client.delete("/api/calendar/feed")
    assert revoked.status_code == 204
    status_after_revoke = await user_client.get("/api/calendar/feed")
    assert status_after_revoke.json() == {
        "active": False,
        "url": None,
        "token_created_at": None,
    }
    assert (
        await user_client.get(f"/api/calendar/feed/{new_token}.ics")
    ).status_code == 404
    assert (
        await user_client.delete("/api/calendar/feed")
    ).status_code == 204
    assert (
        await user_client.post("/api/calendar/feed/rotate")
    ).status_code == 409

    recreated = await user_client.post("/api/calendar/feed")
    assert recreated.status_code == 201
    recreated_url = recreated.json()["url"]
    assert recreated_url is not None
    recreated_token = _token_from_url(recreated_url)
    assert recreated_token != new_token
    assert (
        await user_client.get(f"/api/calendar/feed/{new_token}.ics")
    ).status_code == 404
    assert (
        await user_client.get(f"/api/calendar/feed/{recreated_token}.ics")
    ).status_code == 200


async def test_public_feed_needs_no_session_and_rejects_bad_tokens(
    api_client: AsyncClient,
    app: Any,
    user: User,
    db_session: AsyncSession,
) -> None:
    secret = app.state.settings.calendar_feed_secret
    task = Task(
        user_id=user.id,
        title="Public content",
        due_date=datetime.now(UTC).date(),
    )
    db_session.add(task)
    await db_session.commit()

    feed = await calendar_service.create_feed(db_session, user.id, secret)
    token = calendar_service.build_feed_token(
        secret, user.id, feed.token_nonce or ""
    )

    # No session dependency override has been installed for api_client.
    response = await api_client.get(f"/api/calendar/feed/{token}.ics")
    assert response.status_code == 200
    assert "BEGIN:VCALENDAR" in response.text

    tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
    assert (
        await api_client.get(f"/api/calendar/feed/{tampered}.ics")
    ).status_code == 404
    assert (
        await api_client.get("/api/calendar/feed/not-a-token.ics")
    ).status_code == 404
    assert (
        await api_client.get("/api/calendar/feed/%C3%A9.ics")
    ).status_code == 404
    assert (
        await api_client.get(f"/api/calendar/feed/{token}")
    ).status_code == 404

    wrong_secret = calendar_service.build_feed_token(
        "another-secret-value", user.id, feed.token_nonce or ""
    )
    assert (
        await api_client.get(f"/api/calendar/feed/{wrong_secret}.ics")
    ).status_code == 404

    assert await calendar_service.revoke_feed(db_session, user.id) is True
    assert (
        await api_client.get(f"/api/calendar/feed/{token}.ics")
    ).status_code == 404


async def test_calendar_feed_and_preview_are_account_scoped(
    user_client: AsyncClient,
    user: User,
    other_user: User,
    set_user: Callable[[User], None],
    api_client: AsyncClient,
) -> None:
    await _task(
        user_client,
        "First account private item",
        due_date=datetime.now(UTC).date().isoformat(),
    )
    created = await user_client.post("/api/calendar/feed")
    assert created.status_code == 201
    token = _token_from_url(created.json()["url"])

    set_user(other_user)
    assert (await user_client.get("/api/calendar/feed")).json()["active"] is False
    export = await user_client.get("/api/calendar/export.ics")
    assert export.status_code == 200
    assert "First account private item" not in export.text
    upcoming = await user_client.get("/api/calendar/upcoming")
    assert upcoming.status_code == 200
    assert upcoming.json()["days"] == []

    other_created = await user_client.post("/api/calendar/feed")
    assert other_created.status_code == 201
    other_token = _token_from_url(other_created.json()["url"])
    other_feed = await user_client.get(
        f"/api/calendar/feed/{other_token}.ics"
    )
    assert other_feed.status_code == 200
    assert "First account private item" not in other_feed.text

    rotated = await user_client.post("/api/calendar/feed/rotate")
    assert rotated.status_code == 200
    assert (
        await api_client.get(f"/api/calendar/feed/{token}.ics")
    ).status_code == 200
    assert (
        await user_client.delete("/api/calendar/feed")
    ).status_code == 204
    assert (
        await api_client.get(f"/api/calendar/feed/{token}.ics")
    ).status_code == 200

    set_user(user)
    first_feed = await user_client.get(f"/api/calendar/feed/{token}.ics")
    assert first_feed.status_code == 200
    assert "First account private item" in first_feed.text


async def test_calendar_upcoming_preview_and_include_toggles(
    user_client: AsyncClient,
    user: User,
    db_session: AsyncSession,
) -> None:
    today = datetime.now(UTC).date()
    tomorrow = today + timedelta(days=1)
    later = today + timedelta(days=10)

    due_today = await _task(
        user_client, "Due today item", due_date=today.isoformat()
    )
    await _task(
        user_client, "Due tomorrow item", due_date=tomorrow.isoformat()
    )
    await _task(
        user_client, "Due later item", due_date=later.isoformat()
    )
    await _task(
        user_client,
        "Completed today item",
        due_date=today.isoformat(),
        status="Completed",
    )

    await plan_service.upsert_plan(
        db_session,
        user.id,
        today,
        PlanUpsert(
            items=[
                PlanItemInput(
                    task_id=due_today["id"],
                    planned_minutes=20,
                    is_mit=True,
                )
            ]
        ),
        today=today,
    )
    await plan_service.upsert_plan(
        db_session,
        user.id,
        tomorrow,
        PlanUpsert(items=[], is_rest_day=True),
        today=today,
    )

    response = await user_client.get("/api/calendar/upcoming")
    assert response.status_code == 200
    body = response.json()
    assert body["from_date"] == today.isoformat()
    assert body["to_date"] == (today + timedelta(days=6)).isoformat()
    by_date = {day["date"]: day["events"] for day in body["days"]}
    assert sorted(by_date) == [today.isoformat(), tomorrow.isoformat()]

    today_kinds = {event["kind"] for event in by_date[today.isoformat()]}
    assert today_kinds == {"due", "plan"}
    today_titles = {
        event["title"] for event in by_date[today.isoformat()]
    }
    assert "Due today item" in today_titles
    assert "Daily plan" in today_titles
    assert "Completed today item" in today_titles
    plan_event = next(
        event
        for event in by_date[today.isoformat()]
        if event["kind"] == "plan"
    )
    assert "MIT: Due today item" in " ".join(plan_event["lines"])
    assert any("(20 min)" in line for line in plan_event["lines"])
    assert {
        event["title"] for event in by_date[tomorrow.isoformat()]
    } == {"Due tomorrow item"}
    assert "Due later item" not in response.text

    due_only = await user_client.get(
        "/api/calendar/upcoming", params={"include_planned": False}
    )
    assert due_only.status_code == 200
    for day in due_only.json()["days"]:
        assert all(event["kind"] == "due" for event in day["events"])
    assert not any(
        event["kind"] == "plan"
        for day in due_only.json()["days"]
        for event in day["events"]
    )

    plan_only = await user_client.get(
        "/api/calendar/upcoming", params={"include_due": False}
    )
    assert plan_only.status_code == 200
    assert [
        day["date"] for day in plan_only.json()["days"]
    ] == [today.isoformat()]
    assert all(
        event["kind"] == "plan"
        for day in plan_only.json()["days"]
        for event in day["events"]
    )

    bad_window = await user_client.get(
        "/api/calendar/upcoming", params={"days": 32}
    )
    assert bad_window.status_code == 422


def test_log_redaction_hides_feed_tokens_and_telegram_tokens() -> None:
    token = "payload.signature"
    text = f"GET /api/calendar/feed/{token}.ics HTTP/1.1"
    redacted = _redact_text(text)
    assert token not in redacted
    assert "/api/calendar/feed/[redacted].ics" in redacted

    bot_token = "123456:AA_secretBotToken"
    telegram = (
        f"https://api.telegram.org/bot{bot_token}/sendMessage"
    )
    telegram_redacted = _redact_text(telegram)
    assert bot_token not in telegram_redacted
    assert (
        "https://api.telegram.org/bot[redacted]/sendMessage"
        in telegram_redacted
    )

    record = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        (
            "127.0.0.1:1234",
            "GET",
            f"/api/calendar/feed/{token}.ics",
            "1.1",
            200,
        ),
        None,
    )
    assert _RedactSecretsFilter().filter(record) is True
    message = record.getMessage()
    assert token not in message
    assert "/api/calendar/feed/[redacted].ics" in message

    assert any(
        isinstance(item, _RedactSecretsFilter)
        for item in logging.getLogger("uvicorn.access").filters
    )


@pytest.mark.anyio
async def test_calendar_service_upcoming_uses_account_timezone(
    user_client: AsyncClient,
    user: User,
    db_session: AsyncSession,
) -> None:
    updated = await user_client.patch(
        "/api/settings/commitment",
        json={"timezone": "Pacific/Kiritimati"},
    )
    assert updated.status_code == 200
    await _task(
        user_client,
        "Island task",
        due_date="2026-01-02",
    )

    upcoming = await calendar_service.build_upcoming(
        db_session,
        user.id,
        now=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
    )
    assert upcoming.from_date == date(2026, 1, 2)
    assert upcoming.to_date == date(2026, 1, 8)
    assert upcoming.days[0].date == date(2026, 1, 2)
    assert any(
        event.title == "Island task" for event in upcoming.days[0].events
    )
