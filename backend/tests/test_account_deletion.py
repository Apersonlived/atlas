"""Account deletion tests: confirmation, cascades, and isolation."""

from datetime import date

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    CalendarEvent,
    CalendarFeed,
    CommitmentSettings,
    DailyOutcome,
    DailyPlan,
    DailyPlanItem,
    FocusInterruption,
    FocusSession,
    Idea,
    NotificationLog,
    NotificationSettings,
    Project,
    Reflection,
    Session as SessionRow,
    Task,
    User,
)
from app.services import notification_adapters

pytestmark = pytest.mark.anyio

PASSWORD = "correct horse battery"

OWNED_MODELS = (
    Project,
    Task,
    Idea,
    DailyPlan,
    DailyPlanItem,
    DailyOutcome,
    CommitmentSettings,
    FocusSession,
    FocusInterruption,
    Reflection,
    SessionRow,
    CalendarFeed,
    CalendarEvent,
    NotificationSettings,
    NotificationLog,
)


async def _register(client: AsyncClient, email: str):
    return await client.post(
        "/api/auth/register", json={"email": email, "password": PASSWORD}
    )


async def _seed(
    client: AsyncClient, *, label: str, seed_notifications: bool = False
) -> None:
    project = await client.post(
        "/api/projects", json={"title": f"{label} project"}
    )
    assert project.status_code == 201
    task = await client.post(
        "/api/tasks",
        json={
            "title": f"{label} task",
            "project_id": project.json()["id"],
            "due_date": "2027-01-15",
        },
    )
    assert task.status_code == 201
    task_id = task.json()["id"]
    await client.post("/api/ideas", json={"title": f"{label} idea"})
    await client.put(
        f"/api/plans/{date.today().isoformat()}",
        json={
            "items": [
                {
                    "task_id": task_id,
                    "planned_minutes": 25,
                    "is_mit": True,
                }
            ]
        },
    )
    await client.get("/api/settings/commitment")
    await client.get("/api/momentum")
    await client.get("/api/settings/notifications")
    assert (await client.get("/api/calendar/export.ics")).status_code == 200
    assert (await client.post("/api/calendar/feed")).status_code == 201
    if seed_notifications:
        updated = await client.patch(
            "/api/settings/notifications",
            json={"enabled": True, "destination": "test-topic"},
        )
        assert updated.status_code == 200
        assert (await client.post("/api/notifications/test")).status_code == 200
    focus = await client.post(
        "/api/focus-sessions",
        json={"task_id": task_id, "planned_minutes": 20},
    )
    assert focus.status_code == 201
    focus_id = focus.json()["id"]
    interruption = await client.post(
        f"/api/focus-sessions/{focus_id}/interruptions",
        json={"category": "external", "note": f"{label} distraction"},
    )
    assert interruption.status_code == 201
    finished = await client.post(f"/api/focus-sessions/{focus_id}/finish")
    assert finished.status_code == 200
    reflection = await client.put(
        f"/api/reflections/{date.today().isoformat()}",
        json={"completed_work": f"{label} work", "blockers": f"{label} blocker"},
    )
    assert reflection.status_code == 200


async def _count(session: AsyncSession, model, user_id: int) -> int:
    return int(
        await session.scalar(
            select(func.count())
            .select_from(model)
            .where(model.user_id == user_id)
        )
        or 0
    )


async def _delete(
    client: AsyncClient, *, email: str, password: str = PASSWORD
):
    return await client.request(
        "DELETE",
        "/api/auth/account",
        json={"email": email, "password": password},
    )


async def test_deletion_removes_only_that_account_data(
    app: FastAPI, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def _no_delivery(*args: object, **kwargs: object) -> None:
        return None

    monkeypatch.setattr(notification_adapters, "deliver", _no_delivery)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as first:
        registered = await _register(first, "delete-me@example.com")
        assert registered.status_code == 201
        first_id = registered.json()["id"]
        await _seed(first, label="first", seed_notifications=True)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as second:
            kept = await _register(second, "keep-me@example.com")
            assert kept.status_code == 201
            kept_id = kept.json()["id"]
            await _seed(second, label="second", seed_notifications=True)

            response = await _delete(first, email="delete-me@example.com")

            assert response.status_code == 204
            assert "Max-Age=0" in response.headers["set-cookie"]
            assert (await first.get("/api/auth/me")).status_code == 401

            assert (
                await first.post(
                    "/api/auth/login",
                    json={
                        "email": "delete-me@example.com",
                        "password": PASSWORD,
                    },
                )
            ).status_code == 401

            assert (await second.get("/api/auth/me")).status_code == 200
            bundle = (await second.get("/api/export/json")).json()
            assert [row["title"] for row in bundle["projects"]] == [
                "second project"
            ]
            assert [row["title"] for row in bundle["ideas"]] == ["second idea"]

    assert await db_session.scalar(select(func.count(User.id))) == 1
    for model in OWNED_MODELS:
        assert await _count(db_session, model, first_id) == 0, model.__name__
        assert await _count(db_session, model, kept_id) >= 1, model.__name__


async def test_deletion_requires_the_email_and_password(
    app: FastAPI, db_session: AsyncSession
) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        registered = await _register(client, "confirm@example.com")
        assert registered.status_code == 201
        user_id = registered.json()["id"]
        await _seed(client, label="confirm")

        wrong_email = await _delete(client, email="someone@example.com")
        assert wrong_email.status_code == 400
        assert wrong_email.json()["detail"] == (
            "Type the signed-in email to confirm."
        )

        wrong_password = await _delete(
            client, email="confirm@example.com", password="not the password"
        )
        assert wrong_password.status_code == 400
        assert wrong_password.json()["detail"] == "That password is not correct."

        assert (await client.get("/api/auth/me")).status_code == 200
        assert (
            await db_session.scalar(
                select(func.count(Project.id)).where(Project.user_id == user_id)
            )
            == 1
        )

        confirmed = await _delete(client, email="  Confirm@Example.com ")
        assert confirmed.status_code == 204


async def test_deletion_requires_a_session(app: FastAPI) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await _delete(client, email="nobody@example.com")

    assert response.status_code == 401


async def test_deleted_email_can_register_again(
    app: FastAPI, db_session: AsyncSession
) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        registered = await _register(client, "return@example.com")
        assert registered.status_code == 201
        await _seed(client, label="old")
        assert (
            await _delete(client, email="return@example.com")
        ).status_code == 204

        again = await _register(client, "return@example.com")
        assert again.status_code == 201
        assert again.json()["email"] == "return@example.com"
        assert (await client.get("/api/projects")).json() == []
        assert (await client.get("/api/ideas")).json() == []

    assert await db_session.scalar(select(func.count(User.id))) == 1
