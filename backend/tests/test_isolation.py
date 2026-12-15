"""Cross-account isolation tests for Milestone 1."""

import pytest
from httpx import AsyncClient

from app.models import User

pytestmark = pytest.mark.anyio


async def test_projects_are_isolated_between_accounts(
    user_client: AsyncClient, set_user, other_user: User
) -> None:
    created = await user_client.post(
        "/api/projects", json={"title": "Private project"}
    )
    project_id = created.json()["id"]

    set_user(other_user)

    assert (await user_client.get(f"/api/projects/{project_id}")).status_code == 404
    assert (
        await user_client.patch(
            f"/api/projects/{project_id}", json={"title": "Hijacked"}
        )
    ).status_code == 404
    assert (
        await user_client.delete(f"/api/projects/{project_id}")
    ).status_code == 404
    assert (await user_client.get("/api/projects")).json() == []


async def test_tasks_are_isolated_between_accounts(
    user_client: AsyncClient, set_user, other_user: User
) -> None:
    created = await user_client.post("/api/tasks", json={"title": "Private task"})
    task_id = created.json()["id"]

    set_user(other_user)

    assert (await user_client.get(f"/api/tasks/{task_id}")).status_code == 404
    assert (
        await user_client.patch(
            f"/api/tasks/{task_id}", json={"title": "Hijacked"}
        )
    ).status_code == 404
    assert (await user_client.delete(f"/api/tasks/{task_id}")).status_code == 404
    assert (await user_client.get("/api/tasks")).json() == []


async def test_task_cannot_reference_another_accounts_project(
    user_client: AsyncClient, set_user, other_user: User
) -> None:
    project = await user_client.post(
        "/api/projects", json={"title": "Owner project"}
    )
    project_id = project.json()["id"]

    set_user(other_user)

    response = await user_client.post(
        "/api/tasks", json={"title": "Intruder", "project_id": project_id}
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Project not found for this account."
