"""Portfolio guard and commitment settings."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.anyio


async def test_settings_defaults_and_update(user_client: AsyncClient) -> None:
    defaults = await user_client.get("/api/settings/commitment")
    assert defaults.status_code == 200
    assert defaults.json() == {
        "active_project_limit": 3,
        "daily_capacity_minutes": 180,
        "momentum_enabled": False,
        "timezone": "UTC",
        "week_start": 0,
    }

    updated = await user_client.patch(
        "/api/settings/commitment",
        json={
            "active_project_limit": 5,
            "daily_capacity_minutes": 240,
            "momentum_enabled": True,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["active_project_limit"] == 5
    assert updated.json()["daily_capacity_minutes"] == 240
    assert updated.json()["momentum_enabled"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {"active_project_limit": 0},
        {"daily_capacity_minutes": 0},
        {"daily_capacity_minutes": 2000},
    ],
)
async def test_invalid_settings_are_rejected(
    user_client: AsyncClient, payload: dict[str, object]
) -> None:
    response = await user_client.patch(
        "/api/settings/commitment", json=payload
    )
    assert response.status_code == 422


async def test_active_project_limit_blocks_new_active_projects(
    user_client: AsyncClient,
) -> None:
    for index in range(3):
        response = await user_client.post(
            "/api/projects", json={"title": f"Active {index}", "status": "Active"}
        )
        assert response.status_code == 201

    blocked = await user_client.post(
        "/api/projects", json={"title": "One too many", "status": "Active"}
    )
    assert blocked.status_code == 409
    assert "your limit" in blocked.json()["detail"]

    planned = await user_client.post(
        "/api/projects", json={"title": "Planned is allowed", "status": "Planned"}
    )
    assert planned.status_code == 201

    guard = await user_client.get("/api/projects/guard")
    assert guard.status_code == 200
    body = guard.json()
    assert body["active_count"] == 3
    assert body["limit"] == 3
    assert body["at_limit"] is True
    assert {project["title"] for project in body["active_projects"]} == {
        "Active 0",
        "Active 1",
        "Active 2",
    }


async def test_pausing_one_project_allows_another(
    user_client: AsyncClient,
) -> None:
    first = await user_client.post(
        "/api/projects", json={"title": "First", "status": "Active"}
    )
    await user_client.post(
        "/api/projects", json={"title": "Second", "status": "Active"}
    )
    third = await user_client.post(
        "/api/projects", json={"title": "Third", "status": "Active"}
    )

    paused = await user_client.patch(
        f"/api/projects/{first.json()['id']}", json={"status": "On Hold"}
    )
    assert paused.status_code == 200

    started = await user_client.post(
        "/api/projects", json={"title": "Fourth", "status": "Active"}
    )
    assert started.status_code == 201
    assert third.status_code == 201


async def test_moving_a_planned_project_to_active_is_guarded(
    user_client: AsyncClient,
) -> None:
    for index in range(3):
        await user_client.post(
            "/api/projects", json={"title": f"Active {index}", "status": "Active"}
        )
    planned = await user_client.post(
        "/api/projects", json={"title": "Later", "status": "Planned"}
    )

    response = await user_client.patch(
        f"/api/projects/{planned.json()['id']}", json={"status": "Active"}
    )

    assert response.status_code == 409


async def test_editing_an_active_project_is_never_blocked(
    user_client: AsyncClient,
) -> None:
    for index in range(3):
        await user_client.post(
            "/api/projects", json={"title": f"Active {index}", "status": "Active"}
        )

    response = await user_client.patch(
        "/api/projects/1", json={"title": "Renamed while active"}
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Renamed while active"
