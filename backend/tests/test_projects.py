"""Project CRUD, filtering, and progress tests."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.anyio


async def test_create_project_uses_srs_defaults(
    user_client: AsyncClient,
) -> None:
    response = await user_client.post(
        "/api/projects", json={"title": "  Website refresh  "}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Website refresh"
    assert body["status"] == "Planned"
    assert body["priority"] == "Medium"
    assert body["task_count"] == 0
    assert body["completed_task_count"] == 0
    assert body["created_at"]
    assert body["updated_at"]


@pytest.mark.parametrize(
    "payload",
    [
        {"title": ""},
        {"title": "   "},
        {"title": "x" * 201},
        {"title": "Valid", "status": "Nope"},
        {"title": "Valid", "priority": "Urgent"},
    ],
)
async def test_create_project_rejects_invalid_input(
    user_client: AsyncClient, payload: dict[str, str]
) -> None:
    response = await user_client.post("/api/projects", json=payload)

    assert response.status_code == 422


async def test_get_project_returns_404_when_missing(
    user_client: AsyncClient,
) -> None:
    response = await user_client.get("/api/projects/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found."


async def test_update_project_changes_only_supplied_fields(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post(
        "/api/projects",
        json={
            "title": "Website refresh",
            "description": "Refresh the marketing site.",
            "target_date": "2027-01-20",
        },
    )
    project_id = created.json()["id"]

    response = await user_client.patch(
        f"/api/projects/{project_id}",
        json={"status": "Active", "priority": "High"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "Active"
    assert body["priority"] == "High"
    assert body["description"] == "Refresh the marketing site."
    assert body["target_date"] == "2027-01-20"


async def test_update_project_can_clear_nullable_fields(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post(
        "/api/projects",
        json={"title": "Website refresh", "target_date": "2027-01-20"},
    )
    project_id = created.json()["id"]

    response = await user_client.patch(
        f"/api/projects/{project_id}",
        json={"description": None, "target_date": None},
    )

    assert response.status_code == 200
    assert response.json()["target_date"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {"title": ""},
        {"title": "   "},
        {"title": None},
        {"status": None},
        {"priority": None},
    ],
)
async def test_update_project_rejects_invalid_input(
    user_client: AsyncClient, payload: dict[str, object]
) -> None:
    created = await user_client.post(
        "/api/projects", json={"title": "Website refresh"}
    )
    project_id = created.json()["id"]

    response = await user_client.patch(
        f"/api/projects/{project_id}", json=payload
    )

    assert response.status_code == 422


async def test_list_projects_filters_and_sorts(
    user_client: AsyncClient,
) -> None:
    await user_client.post(
        "/api/projects",
        json={"title": "Low priority", "priority": "Low"},
    )
    await user_client.post(
        "/api/projects",
        json={"title": "Active high", "status": "Active", "priority": "High"},
    )
    await user_client.post(
        "/api/projects",
        json={"title": "Planned medium", "priority": "Medium"},
    )

    active = await user_client.get("/api/projects", params={"status": "Active"})
    assert [item["title"] for item in active.json()] == ["Active high"]

    high = await user_client.get("/api/projects", params={"priority": "High"})
    assert [item["title"] for item in high.json()] == ["Active high"]

    ordered = await user_client.get("/api/projects", params={"sort": "priority"})
    assert [item["priority"] for item in ordered.json()] == [
        "High",
        "Medium",
        "Low",
    ]


async def test_project_task_counts_include_completed(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post(
        "/api/projects", json={"title": "Website refresh"}
    )
    project_id = created.json()["id"]

    first = await user_client.post(
        "/api/tasks", json={"title": "Fix hero", "project_id": project_id}
    )
    await user_client.post(
        "/api/tasks", json={"title": "Rewrite copy", "project_id": project_id}
    )
    await user_client.patch(
        f"/api/tasks/{first.json()['id']}", json={"status": "Completed"}
    )

    response = await user_client.get(f"/api/projects/{project_id}")

    assert response.status_code == 200
    assert response.json()["task_count"] == 2
    assert response.json()["completed_task_count"] == 1


async def test_delete_project_keeps_tasks_as_standalone(
    user_client: AsyncClient,
) -> None:
    project = await user_client.post(
        "/api/projects", json={"title": "Website refresh"}
    )
    project_id = project.json()["id"]
    task = await user_client.post(
        "/api/tasks", json={"title": "Fix hero", "project_id": project_id}
    )
    task_id = task.json()["id"]

    response = await user_client.delete(f"/api/projects/{project_id}")

    assert response.status_code == 204
    assert (await user_client.get(f"/api/projects/{project_id}")).status_code == 404

    remaining = await user_client.get(f"/api/tasks/{task_id}")
    assert remaining.status_code == 200
    assert remaining.json()["project_id"] is None


async def test_project_tasks_route_returns_project_tasks(
    user_client: AsyncClient,
) -> None:
    project = await user_client.post(
        "/api/projects", json={"title": "Website refresh"}
    )
    project_id = project.json()["id"]
    await user_client.post(
        "/api/tasks", json={"title": "Inside", "project_id": project_id}
    )
    await user_client.post("/api/tasks", json={"title": "Standalone"})

    response = await user_client.get(f"/api/projects/{project_id}/tasks")

    assert response.status_code == 200
    assert [task["title"] for task in response.json()] == ["Inside"]
