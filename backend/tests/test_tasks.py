"""Task CRUD, filtering, and completion tests."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.anyio


async def test_create_standalone_task(user_client: AsyncClient) -> None:
    response = await user_client.post(
        "/api/tasks",
        json={
            "title": "  Draft the case study  ",
            "estimated_minutes": 45,
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Draft the case study"
    assert body["project_id"] is None
    assert body["status"] == "Todo"
    assert body["priority"] == "Medium"
    assert body["estimated_minutes"] == 45
    assert body["completed_at"] is None


async def test_create_task_inside_project(user_client: AsyncClient) -> None:
    project = await user_client.post(
        "/api/projects", json={"title": "Website refresh"}
    )
    project_id = project.json()["id"]

    response = await user_client.post(
        "/api/tasks", json={"title": "Fix hero", "project_id": project_id}
    )

    assert response.status_code == 201
    assert response.json()["project_id"] == project_id


async def test_create_task_with_unknown_project_is_rejected(
    user_client: AsyncClient,
) -> None:
    response = await user_client.post(
        "/api/tasks", json={"title": "Fix hero", "project_id": 999}
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Project not found for this account."


@pytest.mark.parametrize(
    "payload",
    [
        {"title": ""},
        {"title": "   "},
        {"title": "Valid", "estimated_minutes": 0},
        {"title": "Valid", "estimated_minutes": -5},
        {"title": "Valid", "status": "Done"},
        {"title": "Valid", "priority": "Urgent"},
    ],
)
async def test_create_task_rejects_invalid_input(
    user_client: AsyncClient, payload: dict[str, object]
) -> None:
    response = await user_client.post("/api/tasks", json=payload)

    assert response.status_code == 422


async def test_completing_task_sets_timestamp_and_reopening_clears_it(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post("/api/tasks", json={"title": "Fix hero"})
    task_id = created.json()["id"]

    completed = await user_client.patch(
        f"/api/tasks/{task_id}", json={"status": "Completed"}
    )

    assert completed.status_code == 200
    assert completed.json()["completed_at"] is not None

    reopened = await user_client.patch(
        f"/api/tasks/{task_id}", json={"status": "In Progress"}
    )

    assert reopened.status_code == 200
    assert reopened.json()["completed_at"] is None


async def test_creating_a_completed_task_records_timestamp(
    user_client: AsyncClient,
) -> None:
    response = await user_client.post(
        "/api/tasks", json={"title": "Already done", "status": "Completed"}
    )

    assert response.status_code == 201
    assert response.json()["completed_at"] is not None


async def test_update_task_can_clear_project_and_due_date(
    user_client: AsyncClient,
) -> None:
    project = await user_client.post(
        "/api/projects", json={"title": "Website refresh"}
    )
    project_id = project.json()["id"]
    created = await user_client.post(
        "/api/tasks",
        json={
            "title": "Fix hero",
            "project_id": project_id,
            "due_date": "2027-01-15",
        },
    )
    task_id = created.json()["id"]

    response = await user_client.patch(
        f"/api/tasks/{task_id}",
        json={"project_id": None, "due_date": None},
    )

    assert response.status_code == 200
    assert response.json()["project_id"] is None
    assert response.json()["due_date"] is None


async def test_update_task_with_unknown_project_is_rejected(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post("/api/tasks", json={"title": "Fix hero"})
    task_id = created.json()["id"]

    response = await user_client.patch(
        f"/api/tasks/{task_id}", json={"project_id": 999}
    )

    assert response.status_code == 422


async def test_list_tasks_filters_and_sorts(
    user_client: AsyncClient,
) -> None:
    project = await user_client.post(
        "/api/projects", json={"title": "Website refresh"}
    )
    project_id = project.json()["id"]

    await user_client.post(
        "/api/tasks", json={"title": "Low standalone", "priority": "Low"}
    )
    await user_client.post(
        "/api/tasks",
        json={"title": "High inside", "priority": "High", "project_id": project_id},
    )
    await user_client.post(
        "/api/tasks", json={"title": "Medium standalone", "priority": "Medium"}
    )

    inside = await user_client.get(
        "/api/tasks", params={"project_id": project_id}
    )
    assert [task["title"] for task in inside.json()] == ["High inside"]

    standalone = await user_client.get("/api/tasks", params={"standalone": True})
    assert {task["title"] for task in standalone.json()} == {
        "Low standalone",
        "Medium standalone",
    }

    ordered = await user_client.get("/api/tasks", params={"sort": "priority"})
    assert [task["priority"] for task in ordered.json()] == [
        "High",
        "Medium",
        "Low",
    ]


async def test_list_tasks_rejects_project_and_standalone_together(
    user_client: AsyncClient,
) -> None:
    response = await user_client.get(
        "/api/tasks", params={"project_id": 1, "standalone": True}
    )

    assert response.status_code == 422


async def test_delete_task_returns_404_afterwards(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post("/api/tasks", json={"title": "Fix hero"})
    task_id = created.json()["id"]

    response = await user_client.delete(f"/api/tasks/{task_id}")

    assert response.status_code == 204
    assert (await user_client.get(f"/api/tasks/{task_id}")).status_code == 404


async def test_get_task_returns_404_when_missing(
    user_client: AsyncClient,
) -> None:
    response = await user_client.get("/api/tasks/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found."
