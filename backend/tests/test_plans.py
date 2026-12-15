"""Daily plan creation, snapshots, workload, and carry-forward."""

from datetime import date, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.plan import PlanItemInput, PlanUpsert
from app.services import plans as plan_service

pytestmark = pytest.mark.anyio


def _day(offset: int = 0) -> str:
    return (date.today() + timedelta(days=offset)).isoformat()


async def _create_task(
    client: AsyncClient, title: str, **fields: object
) -> dict[str, object]:
    response = await client.post("/api/tasks", json={"title": title, **fields})
    assert response.status_code == 201
    return response.json()


async def test_create_plan_for_today(user_client: AsyncClient) -> None:
    first = await _create_task(user_client, "Fix login", estimated_minutes=25)
    second = await _create_task(user_client, "Write states", estimated_minutes=45)

    response = await user_client.put(
        f"/api/plans/{_day()}",
        json={
            "items": [
                {"task_id": first["id"], "planned_minutes": 25, "is_mit": True},
                {"task_id": second["id"], "planned_minutes": 45},
            ]
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["plan_date"] == _day()
    assert body["task_count"] == 2
    assert body["planned_minutes"] == 70
    assert body["capacity_minutes"] == 180
    assert body["over_capacity"] is False
    assert body["read_only"] is False
    assert body["mit_item_id"] == body["items"][0]["id"]

    fetched = await user_client.get(f"/api/plans/{_day()}")
    assert fetched.status_code == 200
    assert fetched.json()["task_count"] == 2


async def test_plan_defaults_minutes_to_effective_estimate(
    user_client: AsyncClient,
) -> None:
    parent = await _create_task(
        user_client, "Parent", estimated_minutes=100
    )
    await _create_task(
        user_client,
        "Child",
        parent_task_id=parent["id"],
        estimated_minutes=20,
    )

    response = await user_client.put(
        f"/api/plans/{_day()}",
        json={"items": [{"task_id": parent["id"]}]},
    )

    assert response.status_code == 200
    assert response.json()["planned_minutes"] == 20


async def test_second_save_replaces_the_plan(
    user_client: AsyncClient,
) -> None:
    first = await _create_task(user_client, "First")
    second = await _create_task(user_client, "Second")

    await user_client.put(
        f"/api/plans/{_day()}",
        json={"items": [{"task_id": first["id"], "is_mit": True}]},
    )
    response = await user_client.put(
        f"/api/plans/{_day()}",
        json={"items": [{"task_id": second["id"], "is_mit": True}]},
    )

    body = response.json()
    assert body["task_count"] == 1
    assert body["items"][0]["task_title"] == "Second"
    assert body["items"][0]["is_mit"] is True
    assert body["mit_item_id"] == body["items"][0]["id"]


async def test_snapshot_survives_rename_and_delete(
    user_client: AsyncClient,
) -> None:
    task = await _create_task(user_client, "Original title")
    await user_client.put(
        f"/api/plans/{_day()}",
        json={"items": [{"task_id": task["id"], "is_mit": True}]},
    )

    await user_client.patch(
        f"/api/tasks/{task['id']}", json={"title": "Renamed later"}
    )
    after_rename = await user_client.get(f"/api/plans/{_day()}")
    assert after_rename.json()["items"][0]["task_title"] == "Original title"

    await user_client.delete(f"/api/tasks/{task['id']}")
    after_delete = await user_client.get(f"/api/plans/{_day()}")
    item = after_delete.json()["items"][0]
    assert item["task_title"] == "Original title"
    assert item["task_id"] is None


async def test_past_plan_is_read_only(
    user_client: AsyncClient, db_session: AsyncSession, user
) -> None:
    task = await _create_task(user_client, "Yesterday task")
    yesterday = date.today() - timedelta(days=1)
    await plan_service.upsert_plan(
        db_session,
        user.id,
        yesterday,
        PlanUpsert(
            items=[PlanItemInput(task_id=task["id"], is_mit=True)]
        ),
        today=yesterday,
    )

    fetched = await user_client.get(f"/api/plans/{yesterday.isoformat()}")
    assert fetched.status_code == 200
    assert fetched.json()["read_only"] is True

    response = await user_client.put(
        f"/api/plans/{yesterday.isoformat()}",
        json={"items": []},
    )
    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Past plans are history and cannot be changed."
    )


async def test_plan_rejects_duplicate_tasks_and_multiple_mits(
    user_client: AsyncClient,
) -> None:
    task = await _create_task(user_client, "Only task")

    duplicate = await user_client.put(
        f"/api/plans/{_day()}",
        json={
            "items": [
                {"task_id": task["id"]},
                {"task_id": task["id"]},
            ]
        },
    )
    assert duplicate.status_code == 422

    two_mits = await user_client.put(
        f"/api/plans/{_day()}",
        json={
            "items": [
                {"task_id": task["id"], "is_mit": True},
                {"task_id": task["id"], "is_mit": True},
            ]
        },
    )
    assert two_mits.status_code == 422


async def test_rest_day_cannot_contain_items(
    user_client: AsyncClient,
) -> None:
    task = await _create_task(user_client, "Task")

    response = await user_client.put(
        f"/api/plans/{_day()}",
        json={"is_rest_day": True, "items": [{"task_id": task["id"]}]},
    )

    assert response.status_code == 422


async def test_plan_rejects_unknown_task(
    user_client: AsyncClient,
) -> None:
    response = await user_client.put(
        f"/api/plans/{_day()}",
        json={"items": [{"task_id": 999}]},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Task not found for this account."


async def test_over_capacity_is_soft_and_visible(
    user_client: AsyncClient,
) -> None:
    await user_client.patch(
        "/api/settings/commitment", json={"daily_capacity_minutes": 30}
    )
    task = await _create_task(user_client, "Long task", estimated_minutes=45)

    response = await user_client.put(
        f"/api/plans/{_day()}",
        json={"items": [{"task_id": task["id"], "planned_minutes": 45}]},
    )

    assert response.status_code == 200
    assert response.json()["over_capacity"] is True
    assert response.json()["capacity_minutes"] == 30


async def test_carry_forward_copies_only_unfinished_items(
    user_client: AsyncClient, db_session: AsyncSession, user
) -> None:
    finished = await _create_task(user_client, "Finished")
    unfinished = await _create_task(user_client, "Unfinished")
    yesterday = date.today() - timedelta(days=1)

    await plan_service.upsert_plan(
        db_session,
        user.id,
        yesterday,
        PlanUpsert(
            items=[
                PlanItemInput(
                    task_id=finished["id"], planned_minutes=20, is_mit=True
                ),
                PlanItemInput(task_id=unfinished["id"], planned_minutes=35),
            ]
        ),
        today=yesterday,
    )
    await user_client.patch(
        f"/api/tasks/{finished['id']}", json={"status": "Completed"}
    )

    candidates = await user_client.get(
        f"/api/plans/{_day()}/carry-forward"
    )
    assert candidates.status_code == 200
    body = candidates.json()
    assert len(body) == 1
    assert body[0]["task_id"] == unfinished["id"]
    assert body[0]["source_date"] == yesterday.isoformat()

    carried = await user_client.post(f"/api/plans/{_day()}/carry-forward")
    assert carried.status_code == 200
    assert carried.json()["task_count"] == 1
    assert carried.json()["items"][0]["task_title"] == "Unfinished"

    again = await user_client.post(f"/api/plans/{_day()}/carry-forward")
    assert again.status_code == 404

    history = await user_client.get(f"/api/plans/{yesterday.isoformat()}")
    assert history.status_code == 200
    assert history.json()["task_count"] == 2
    assert history.json()["read_only"] is True


async def test_carry_forward_skips_tasks_already_planned(
    user_client: AsyncClient, db_session: AsyncSession, user
) -> None:
    task = await _create_task(user_client, "Already planned")
    yesterday = date.today() - timedelta(days=1)
    await plan_service.upsert_plan(
        db_session,
        user.id,
        yesterday,
        PlanUpsert(
            items=[PlanItemInput(task_id=task["id"], is_mit=True)]
        ),
        today=yesterday,
    )

    await user_client.put(
        f"/api/plans/{_day()}",
        json={"items": [{"task_id": task["id"], "is_mit": True}]},
    )
    candidates = await user_client.get(f"/api/plans/{_day()}/carry-forward")
    assert candidates.json() == []


async def test_plan_requires_owned_task(
    user_client: AsyncClient, user, set_user, other_user
) -> None:
    set_user(other_user)
    other_task = await user_client.post("/api/tasks", json={"title": "Theirs"})
    other_task_id = other_task.json()["id"]
    set_user(user)

    response = await user_client.put(
        f"/api/plans/{_day()}",
        json={"items": [{"task_id": other_task_id}]},
    )

    assert response.status_code == 422


async def test_other_accounts_plan_is_not_visible(
    user_client: AsyncClient, user, set_user, other_user
) -> None:
    set_user(other_user)
    task = await user_client.post("/api/tasks", json={"title": "Theirs"})
    await user_client.put(
        f"/api/plans/{_day()}",
        json={"items": [{"task_id": task.json()["id"], "is_mit": True}]},
    )
    set_user(user)

    assert (await user_client.get(f"/api/plans/{_day()}")).status_code == 404
