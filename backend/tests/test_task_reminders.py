"""Per-task reminder field validation and normalization."""

from datetime import UTC, datetime

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.anyio


async def test_create_task_reminder_requires_time_when_enabled(
    user_client: AsyncClient,
) -> None:
    missing = await user_client.post(
        "/api/tasks",
        json={"title": "Missing reminder time", "reminder_enabled": True},
    )
    assert missing.status_code == 422
    listed = await user_client.get("/api/tasks")
    assert listed.json() == []


async def test_create_task_reminder_normalizes_time_to_utc(
    user_client: AsyncClient,
) -> None:
    response = await user_client.post(
        "/api/tasks",
        json={
            "title": "Timed reminder",
            "reminder_enabled": True,
            "reminder_at": "2026-12-18T09:30:00-05:00",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["reminder_enabled"] is True
    assert datetime.fromisoformat(body["reminder_at"]) == datetime(
        2026, 12, 18, 14, 30, tzinfo=UTC
    )

    naive = await user_client.post(
        "/api/tasks",
        json={
            "title": "Naive reminder",
            "reminder_enabled": True,
            "reminder_at": "2026-12-18T09:30:00",
        },
    )
    assert naive.status_code == 422

    disabled_with_time = await user_client.post(
        "/api/tasks",
        json={
            "title": "Disabled reminder",
            "reminder_enabled": False,
            "reminder_at": "2026-12-18T09:30:00Z",
        },
    )
    assert disabled_with_time.status_code == 201
    assert disabled_with_time.json()["reminder_enabled"] is False
    assert disabled_with_time.json()["reminder_at"] is None


async def test_patch_task_reminder_consistency(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post(
        "/api/tasks", json={"title": "Reminder patch"}
    )
    assert created.status_code == 201
    task_id = created.json()["id"]
    assert created.json()["reminder_enabled"] is False
    assert created.json()["reminder_at"] is None

    enable_without_time = await user_client.patch(
        f"/api/tasks/{task_id}", json={"reminder_enabled": True}
    )
    assert enable_without_time.status_code == 422
    assert enable_without_time.json()["detail"] == (
        "Set a reminder time or turn the reminder off."
    )

    enabled = await user_client.patch(
        f"/api/tasks/{task_id}",
        json={
            "reminder_enabled": True,
            "reminder_at": "2026-12-19T08:00:00+02:00",
        },
    )
    assert enabled.status_code == 200
    assert enabled.json()["reminder_enabled"] is True
    assert datetime.fromisoformat(
        enabled.json()["reminder_at"]
    ) == datetime(2026, 12, 19, 6, 0, tzinfo=UTC)

    cleared = await user_client.patch(
        f"/api/tasks/{task_id}", json={"reminder_enabled": False}
    )
    assert cleared.status_code == 200
    assert cleared.json()["reminder_enabled"] is False
    assert cleared.json()["reminder_at"] is None

    null_time = await user_client.patch(
        f"/api/tasks/{task_id}",
        json={"reminder_enabled": True, "reminder_at": None},
    )
    assert null_time.status_code == 422

    naive = await user_client.patch(
        f"/api/tasks/{task_id}",
        json={
            "reminder_enabled": True,
            "reminder_at": "2026-12-19T08:00:00",
        },
    )
    assert naive.status_code == 422

    fetched = await user_client.get(f"/api/tasks/{task_id}")
    assert fetched.status_code == 200
    assert fetched.json()["reminder_enabled"] is False
    assert fetched.json()["reminder_at"] is None
