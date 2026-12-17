"""Data export API tests."""

import csv
import io
from datetime import date, datetime

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    CommitmentSettings,
    NotificationSettings,
    User,
)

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
    task_id = task.json()["id"]
    await client.post(
        "/api/ideas",
        json={"title": "Print run", "note": "Ask the local shop"},
    )
    await client.put(
        f"/api/plans/{_day()}",
        json={
            "items": [
                {
                    "task_id": task_id,
                    "planned_minutes": 40,
                    "is_mit": True,
                }
            ]
        },
    )
    focus = await client.post(
        "/api/focus-sessions",
        json={"task_id": task_id, "planned_minutes": 25},
    )
    assert focus.status_code == 201
    focus_id = focus.json()["id"]
    await client.post(
        f"/api/focus-sessions/{focus_id}/interruptions",
        json={"category": "internal", "note": "Phone"},
    )
    await client.post(
        f"/api/focus-sessions/{focus_id}/finish", json={"note": "Done"}
    )
    await client.put(
        f"/api/reflections/{_day()}",
        json={"completed_work": "Cover sketched", "blockers": "Waiting on ink"},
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
    assert bundle["schema_version"] == "1.2"
    assert datetime.fromisoformat(bundle["exported_at"]).tzinfo is not None
    assert bundle["account"]["email"] == user.email

    assert [row["id"] for row in bundle["projects"]] == [project["id"]]
    assert bundle["projects"][0]["status"] == "Planned"
    assert bundle["tasks"][0]["id"] == task["id"]
    assert bundle["tasks"][0]["project_id"] == project["id"]
    assert bundle["tasks"][0]["reminder_enabled"] is False
    assert bundle["tasks"][0]["reminder_at"] is None
    assert bundle["ideas"][0]["status"] == "parked"
    assert bundle["commitment_settings"]["active_project_limit"] == 3
    assert bundle["commitment_settings"]["timezone"] == "UTC"
    assert bundle["commitment_settings"]["week_start"] == 0
    assert bundle["notification_settings"]["enabled"] is False
    assert bundle["notification_settings"]["channel"] == "ntfy"
    assert bundle["notification_settings"]["daily_cap"] == 5
    assert bundle["calendar_feed"] == {
        "active": False,
        "token_created_at": None,
    }
    assert bundle["notification_logs"] == []

    assert len(bundle["daily_plans"]) == 1
    plan = bundle["daily_plans"][0]
    assert plan["plan_date"] == _day()
    assert plan["items"][0]["task_title"] == "Sketch the cover"
    assert plan["items"][0]["is_mit"] is True
    assert plan["items"][0]["planned_minutes"] == 40

    assert len(bundle["focus_sessions"]) == 1
    focus = bundle["focus_sessions"][0]
    assert focus["task_title"] == "Sketch the cover"
    assert focus["status"] == "completed"
    assert focus["planned_minutes"] == 25
    assert focus["closing_note"] == "Done"
    assert len(focus["interruptions"]) == 1
    assert focus["interruptions"][0]["session_id"] == focus["id"]
    assert focus["interruptions"][0]["category"] == "internal"
    assert focus["interruptions"][0]["note"] == "Phone"

    assert len(bundle["reflections"]) == 1
    reflection = bundle["reflections"][0]
    assert reflection["reflection_date"] == _day()
    assert reflection["completed_work"] == "Cover sketched"
    assert reflection["blockers"] == "Waiting on ink"
    assert reflection["distractions"] is None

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
    assert bundle["focus_sessions"] == []
    assert bundle["reflections"] == []


async def test_export_does_not_create_empty_settings_rows(
    user_client: AsyncClient, db_session: AsyncSession
) -> None:
    response = await user_client.get("/api/export/json")

    settings = response.json()["commitment_settings"]
    assert settings["active_project_limit"] == 3
    assert settings["daily_capacity_minutes"] == 180
    assert settings["momentum_enabled"] is False
    assert settings["timezone"] == "UTC"
    assert settings["week_start"] == 0
    assert settings["created_at"] is None

    count = await db_session.scalar(
        select(func.count()).select_from(CommitmentSettings)
    )
    assert count == 0
    notification_settings = response.json()["notification_settings"]
    assert notification_settings["enabled"] is False
    assert notification_settings["created_at"] is None
    assert await db_session.scalar(
        select(func.count()).select_from(NotificationSettings)
    ) == 0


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
    assert tasks[0]["reminder_enabled"] == "false"
    assert tasks[0]["reminder_at"] == ""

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

    sessions = list(
        csv.DictReader(
            io.StringIO(
                (
                    await user_client.get("/api/export/csv/focus-sessions")
                ).text
            )
        )
    )
    assert list(sessions[0].keys()) == [
        "id",
        "task_id",
        "task_title",
        "planned_minutes",
        "status",
        "started_at",
        "ended_at",
        "paused_at",
        "paused_seconds",
        "actual_seconds",
        "closing_note",
        "created_at",
        "updated_at",
    ]
    assert sessions[0]["task_id"] == str(task["id"])
    assert sessions[0]["task_title"] == "Sketch the cover"
    assert sessions[0]["planned_minutes"] == "25"
    assert sessions[0]["status"] == "completed"
    assert sessions[0]["closing_note"] == "Done"

    interruptions = list(
        csv.DictReader(
            io.StringIO(
                (
                    await user_client.get(
                        "/api/export/csv/focus-interruptions"
                    )
                ).text
            )
        )
    )
    assert list(interruptions[0].keys()) == [
        "id",
        "session_id",
        "category",
        "note",
        "created_at",
        "updated_at",
    ]
    assert interruptions[0]["session_id"] == sessions[0]["id"]
    assert interruptions[0]["category"] == "internal"
    assert interruptions[0]["note"] == "Phone"

    reflections = list(
        csv.DictReader(
            io.StringIO(
                (await user_client.get("/api/export/csv/reflections")).text
            )
        )
    )
    assert list(reflections[0].keys()) == [
        "id",
        "reflection_date",
        "completed_work",
        "blockers",
        "distractions",
        "notes",
        "created_at",
        "updated_at",
    ]
    assert reflections[0]["reflection_date"] == _day()
    assert reflections[0]["completed_work"] == "Cover sketched"
    assert reflections[0]["blockers"] == "Waiting on ink"
    assert reflections[0]["distractions"] == ""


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
    response = await user_client.get("/api/export/csv/unknown-entity")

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
