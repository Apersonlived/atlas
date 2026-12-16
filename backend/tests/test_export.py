"""Data export API tests."""

import csv
import io
from datetime import date, datetime

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CommitmentSettings, User

pytestmark = pytest.mark.anyio


def _day() -> str:
    return date.today().isoformat()


async def _seed(client: AsyncClient) -> tuple[dict, dict]:
    project = await client.post(
        "/api/projects",
        json={
            "title": "Ship a zine",
            "description": "Eight pages about tea",
            "status": "Planned",
            "priority": "High",
        },
    )
    task = await client.post(
        "/api/tasks",
        json={
            "title": "Sketch the cover",
            "project_id": project.json()["id"],
            "estimated_minutes": 40,
        },
    )
    await client.post(
        "/api/ideas",
        json={"title": "Print run", "note": "Ask the local shop"},
    )
    await client.put(
        f"/api/plans/{_day()}",
        json={
            "items": [
                {
                    "task_id": task.json()["id"],
                    "planned_minutes": 40,
                    "is_mit": True,
                }
            ]
        },
    )
    return project.json(), task.json()


async def test_json_bundle_includes_every_owned_entity(
    user_client: AsyncClient, user: User
) -> None:
    project, task = await _seed(user_client)

    response = await user_client.get("/api/export/json")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert "attachment" in response.headers["content-disposition"]
    assert (
        f'filename="atlas-export-{_day()}.json"'
        in response.headers["content-disposition"]
    )

    bundle = response.json()
    assert bundle["schema_version"] == "1.0"
    assert datetime.fromisoformat(bundle["exported_at"]).tzinfo is not None
    assert bundle["account"]["email"] == user.email

    assert [row["id"] for row in bundle["projects"]] == [project["id"]]
    assert bundle["projects"][0]["status"] == "Planned"
    assert bundle["tasks"][0]["id"] == task["id"]
    assert bundle["tasks"][0]["project_id"] == project["id"]
    assert bundle["ideas"][0]["status"] == "parked"
    assert bundle["commitment_settings"]["active_project_limit"] == 3

    assert len(bundle["daily_plans"]) == 1
    plan = bundle["daily_plans"][0]
    assert plan["plan_date"] == _day()
    assert plan["items"][0]["task_title"] == "Sketch the cover"
    assert plan["items"][0]["is_mit"] is True
    assert plan["items"][0]["planned_minutes"] == 40

    assert "password_hash" not in response.text
    assert "session_token" not in response.text


async def test_json_bundle_is_scoped_to_the_current_account(
    user_client: AsyncClient, other_user: User, set_user
) -> None:
    await _seed(user_client)

    set_user(other_user)
    response = await user_client.get("/api/export/json")

    assert response.status_code == 200
    bundle = response.json()
    assert bundle["account"]["email"] == other_user.email
    assert bundle["projects"] == []
    assert bundle["tasks"] == []
    assert bundle["ideas"] == []
    assert bundle["daily_plans"] == []
    assert bundle["daily_outcomes"] == []


async def test_export_does_not_create_empty_settings_rows(
    user_client: AsyncClient, db_session: AsyncSession
) -> None:
    response = await user_client.get("/api/export/json")

    settings = response.json()["commitment_settings"]
    assert settings["active_project_limit"] == 3
    assert settings["daily_capacity_minutes"] == 180
    assert settings["momentum_enabled"] is False
    assert settings["created_at"] is None

    count = await db_session.scalar(
        select(func.count()).select_from(CommitmentSettings)
    )
    assert count == 0


async def test_csv_entities_have_stable_headers_and_scoped_rows(
    user_client: AsyncClient,
) -> None:
    project, task = await _seed(user_client)

    projects = await user_client.get("/api/export/csv/projects")
    assert projects.status_code == 200
    assert projects.headers["content-type"].startswith("text/csv")
    assert (
        f'filename="atlas-projects-{_day()}.csv"'
        in projects.headers["content-disposition"]
    )

    project_rows = list(csv.DictReader(io.StringIO(projects.text)))
    assert list(project_rows[0].keys()) == [
        "id",
        "title",
        "description",
        "status",
        "priority",
        "start_date",
        "target_date",
        "created_at",
        "updated_at",
    ]
    assert project_rows[0]["title"] == "Ship a zine"
    assert project_rows[0]["description"] == "Eight pages about tea"

    tasks = list(
        csv.DictReader(
            io.StringIO(
                (await user_client.get("/api/export/csv/tasks")).text
            )
        )
    )
    assert tasks[0]["id"] == str(task["id"])
    assert tasks[0]["project_id"] == str(project["id"])
    assert tasks[0]["estimated_minutes"] == "40"

    ideas = list(
        csv.DictReader(
            io.StringIO(
                (await user_client.get("/api/export/csv/ideas")).text
            )
        )
    )
    assert ideas[0]["title"] == "Print run"
    assert ideas[0]["status"] == "parked"

    plans = list(
        csv.DictReader(
            io.StringIO(
                (await user_client.get("/api/export/csv/daily-plans")).text
            )
        )
    )
    assert plans[0]["plan_date"] == _day()
    assert plans[0]["is_rest_day"] == "false"

    items = list(
        csv.DictReader(
            io.StringIO(
                (
                    await user_client.get("/api/export/csv/daily-plan-items")
                ).text
            )
        )
    )
    assert items[0]["task_title"] == "Sketch the cover"
    assert items[0]["is_mit"] == "true"

    outcomes = await user_client.get("/api/export/csv/daily-outcomes")
    assert outcomes.status_code == 200
    assert outcomes.text == (
        "id,outcome_date,state,freezes_earned,freezes_used,"
        "created_at,updated_at\n"
    )


async def test_empty_csv_keeps_its_headers(user_client: AsyncClient) -> None:
    response = await user_client.get("/api/export/csv/projects")

    assert response.status_code == 200
    assert response.text == (
        "id,title,description,status,priority,start_date,target_date,"
        "created_at,updated_at\n"
    )


async def test_export_rejects_unknown_csv_entities(
    user_client: AsyncClient,
) -> None:
    response = await user_client.get("/api/export/csv/reflections")

    assert response.status_code == 422


async def test_export_quotes_multiline_and_comma_values(
    user_client: AsyncClient,
) -> None:
    await user_client.post(
        "/api/projects",
        json={
            "title": "Tea, coffee & calm",
            "description": "Line one\nLine two",
        },
    )

    response = await user_client.get("/api/export/csv/projects")
    rows = list(csv.DictReader(io.StringIO(response.text)))

    assert rows[0]["title"] == "Tea, coffee & calm"
    assert rows[0]["description"] == "Line one\nLine two"
