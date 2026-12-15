"""One-level subtask rules and parent progress."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.anyio


async def test_subtask_inherits_parent_project_and_progress(
    user_client: AsyncClient,
) -> None:
    project = await user_client.post(
        "/api/projects", json={"title": "Website refresh"}
    )
    project_id = project.json()["id"]
    parent = await user_client.post(
        "/api/tasks",
        json={
            "title": "Fix the hero layout",
            "project_id": project_id,
            "estimated_minutes": 100,
        },
    )
    parent_id = parent.json()["id"]

    child = await user_client.post(
        "/api/tasks",
        json={
            "title": "Replace image",
            "parent_task_id": parent_id,
            "estimated_minutes": 20,
        },
    )
    assert child.status_code == 201
    child_body = child.json()
    assert child_body["project_id"] == project_id
    assert child_body["parent_task_id"] == parent_id

    second = await user_client.post(
        "/api/tasks",
        json={
            "title": "Check mobile spacing",
            "parent_task_id": parent_id,
            "estimated_minutes": 15,
        },
    )
    assert second.status_code == 201

    refreshed = await user_client.get(f"/api/tasks/{parent_id}")
    body = refreshed.json()
    assert body["subtask_count"] == 2
    assert body["completed_subtask_count"] == 0
    # The parent's own 100-minute estimate is ignored for planning.
    assert body["effective_estimated_minutes"] == 35
    assert body["estimated_minutes"] == 100

    completed = await user_client.patch(
        f"/api/tasks/{child_body['id']}", json={"status": "Completed"}
    )
    assert completed.status_code == 200
    refreshed = await user_client.get(f"/api/tasks/{parent_id}")
    assert refreshed.json()["completed_subtask_count"] == 1
    assert refreshed.json()["status"] == "Todo"


async def test_grandchild_is_rejected(user_client: AsyncClient) -> None:
    parent = await user_client.post("/api/tasks", json={"title": "Parent"})
    parent_id = parent.json()["id"]
    child = await user_client.post(
        "/api/tasks", json={"title": "Child", "parent_task_id": parent_id}
    )
    child_id = child.json()["id"]

    response = await user_client.post(
        "/api/tasks", json={"title": "Grandchild", "parent_task_id": child_id}
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Subtasks cannot have subtasks."


async def test_parent_with_subtasks_cannot_become_subtask(
    user_client: AsyncClient,
) -> None:
    parent = await user_client.post("/api/tasks", json={"title": "Parent"})
    parent_id = parent.json()["id"]
    await user_client.post(
        "/api/tasks", json={"title": "Child", "parent_task_id": parent_id}
    )
    other = await user_client.post("/api/tasks", json={"title": "Other"})
    other_id = other.json()["id"]

    response = await user_client.patch(
        f"/api/tasks/{parent_id}", json={"parent_task_id": other_id}
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "A task with subtasks cannot become a subtask."
    )


async def test_task_cannot_be_its_own_parent(user_client: AsyncClient) -> None:
    task = await user_client.post("/api/tasks", json={"title": "Solo"})
    task_id = task.json()["id"]

    response = await user_client.patch(
        f"/api/tasks/{task_id}", json={"parent_task_id": task_id}
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "A task cannot be its own parent."


async def test_unknown_parent_is_rejected(user_client: AsyncClient) -> None:
    response = await user_client.post(
        "/api/tasks", json={"title": "Child", "parent_task_id": 999}
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "Parent task not found for this account."
    )


async def test_changing_parent_project_moves_subtasks(
    user_client: AsyncClient,
) -> None:
    first = await user_client.post("/api/projects", json={"title": "First"})
    second = await user_client.post("/api/projects", json={"title": "Second"})
    first_id = first.json()["id"]
    second_id = second.json()["id"]

    parent = await user_client.post(
        "/api/tasks", json={"title": "Parent", "project_id": first_id}
    )
    parent_id = parent.json()["id"]
    child = await user_client.post(
        "/api/tasks", json={"title": "Child", "parent_task_id": parent_id}
    )
    child_id = child.json()["id"]

    moved = await user_client.patch(
        f"/api/tasks/{parent_id}", json={"project_id": second_id}
    )
    assert moved.status_code == 200

    child_after = await user_client.get(f"/api/tasks/{child_id}")
    assert child_after.json()["project_id"] == second_id


async def test_deleting_parent_cascades_to_subtasks(
    user_client: AsyncClient,
) -> None:
    parent = await user_client.post("/api/tasks", json={"title": "Parent"})
    parent_id = parent.json()["id"]
    child = await user_client.post(
        "/api/tasks", json={"title": "Child", "parent_task_id": parent_id}
    )
    child_id = child.json()["id"]

    assert (
        await user_client.delete(f"/api/tasks/{parent_id}")
    ).status_code == 204
    assert (await user_client.get(f"/api/tasks/{child_id}")).status_code == 404


async def test_other_accounts_parent_is_rejected(
    user_client: AsyncClient,
    user,
    set_user,
    other_user,
) -> None:
    set_user(other_user)
    other_task = await user_client.post("/api/tasks", json={"title": "Theirs"})
    other_task_id = other_task.json()["id"]
    set_user(user)

    response = await user_client.post(
        "/api/tasks", json={"title": "Child", "parent_task_id": other_task_id}
    )

    assert response.status_code == 422
