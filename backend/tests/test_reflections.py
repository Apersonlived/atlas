"""Daily reflection and weekly summary tests."""

from datetime import UTC, date, datetime, time, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DailyPlan, DailyPlanItem, Reflection, Task, User
from app.models.enums import TaskStatus
from app.services import focus as focus_service

pytestmark = pytest.mark.anyio


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch):
    state = {"now": datetime(2026, 1, 1, 9, 0, tzinfo=UTC)}
    monkeypatch.setattr(focus_service, "_now", lambda: state["now"])
    return state


async def test_reflection_upsert_list_and_isolation(
    user_client: AsyncClient,
    user: User,
    other_user: User,
    set_user,
) -> None:
    today = date.today()
    yesterday = today - timedelta(days=1)

    created = await user_client.put(
        f"/api/reflections/{today.isoformat()}",
        json={
            "completed_work": "  Finished the draft  ",
            "blockers": "Waiting on review",
            "distractions": "   ",
            "notes": "Good pace",
        },
    )
    assert created.status_code == 200
    body = created.json()
    assert body["reflection_date"] == today.isoformat()
    assert body["completed_work"] == "Finished the draft"
    assert body["blockers"] == "Waiting on review"
    assert body["distractions"] is None
    assert body["notes"] == "Good pace"

    fetched = await user_client.get(f"/api/reflections/{today.isoformat()}")
    assert fetched.status_code == 200
    assert fetched.json() == body

    replaced = await user_client.put(
        f"/api/reflections/{today.isoformat()}",
        json={"blockers": "Only this remains"},
    )
    assert replaced.status_code == 200
    replaced_body = replaced.json()
    assert replaced_body["id"] == body["id"]
    assert replaced_body["blockers"] == "Only this remains"
    assert replaced_body["completed_work"] is None
    assert replaced_body["distractions"] is None
    assert replaced_body["notes"] is None

    missing = await user_client.get(
        f"/api/reflections/{yesterday.isoformat()}"
    )
    assert missing.status_code == 404

    future = await user_client.put(
        f"/api/reflections/{(today + timedelta(days=1)).isoformat()}",
        json={"completed_work": "Not yet"},
    )
    assert future.status_code == 422
    assert future.json()["detail"] == (
        "Reflections cannot be written for a future date."
    )

    empty = await user_client.put(
        f"/api/reflections/{yesterday.isoformat()}",
        json={"completed_work": "   ", "blockers": ""},
    )
    assert empty.status_code == 422
    blank = await user_client.put(
        f"/api/reflections/{yesterday.isoformat()}", json={}
    )
    assert blank.status_code == 422
    too_long = await user_client.put(
        f"/api/reflections/{yesterday.isoformat()}",
        json={"completed_work": "x" * 5001},
    )
    assert too_long.status_code == 422

    earlier = await user_client.put(
        f"/api/reflections/{yesterday.isoformat()}",
        json={"completed_work": "Yesterday's work"},
    )
    assert earlier.status_code == 200

    removed = await user_client.delete(
        f"/api/reflections/{yesterday.isoformat()}"
    )
    assert removed.status_code == 204
    assert (
        await user_client.get(f"/api/reflections/{yesterday.isoformat()}")
    ).status_code == 404
    assert (
        await user_client.delete(f"/api/reflections/{yesterday.isoformat()}")
    ).status_code == 404
    restored = await user_client.put(
        f"/api/reflections/{yesterday.isoformat()}",
        json={"completed_work": "Yesterday's work"},
    )
    assert restored.status_code == 200
    assert restored.json()["id"] != earlier.json()["id"]

    listed = await user_client.get("/api/reflections")
    assert listed.status_code == 200
    assert [row["reflection_date"] for row in listed.json()] == [
        today.isoformat(),
        yesterday.isoformat(),
    ]

    window = await user_client.get(
        "/api/reflections",
        params={
            "from_date": yesterday.isoformat(),
            "to_date": yesterday.isoformat(),
        },
    )
    assert [row["reflection_date"] for row in window.json()] == [
        yesterday.isoformat()
    ]

    limited = await user_client.get("/api/reflections", params={"limit": 1})
    assert len(limited.json()) == 1

    bad_range = await user_client.get(
        "/api/reflections",
        params={
            "from_date": today.isoformat(),
            "to_date": yesterday.isoformat(),
        },
    )
    assert bad_range.status_code == 422

    # Another account sees none of the first account's reflections.
    set_user(other_user)
    assert (await user_client.get("/api/reflections")).json() == []
    assert (
        await user_client.get(f"/api/reflections/{today.isoformat()}")
    ).status_code == 404
    other_created = await user_client.put(
        f"/api/reflections/{today.isoformat()}",
        json={"completed_work": "Other account work"},
    )
    assert other_created.status_code == 200
    assert other_created.json()["id"] != body["id"]

    set_user(user)
    first_again = await user_client.get(f"/api/reflections/{today.isoformat()}")
    assert first_again.json()["blockers"] == "Only this remains"


async def test_weekly_summary_aggregates_focus_tasks_and_reflections(
    user_client: AsyncClient,
    user: User,
    clock,
    db_session: AsyncSession,
) -> None:
    today = date.today()
    week_start = today - timedelta(days=today.weekday()) - timedelta(days=7)
    week_end = week_start + timedelta(days=6)

    task_a_response = await user_client.post(
        "/api/tasks", json={"title": "Draft report"}
    )
    task_b_response = await user_client.post(
        "/api/tasks", json={"title": "Review notes"}
    )
    task_a = task_a_response.json()["id"]
    task_b = task_b_response.json()["id"]

    def at(day: int, hour: int, minute: int = 0) -> datetime:
        return datetime.combine(
            week_start + timedelta(days=day),
            time(hour, minute),
            tzinfo=UTC,
        )

    # Monday: 25 planned, one internal interruption, 5 paused minutes,
    # 50 wall minutes -> 45 actual focus minutes.
    clock["now"] = at(0, 9, 0)
    first = await user_client.post(
        "/api/focus-sessions",
        json={"task_id": task_a, "planned_minutes": 25},
    )
    first_id = first.json()["id"]
    clock["now"] = at(0, 9, 5)
    await user_client.post(
        f"/api/focus-sessions/{first_id}/interruptions",
        json={"category": "internal"},
    )
    clock["now"] = at(0, 9, 15)
    await user_client.post(f"/api/focus-sessions/{first_id}/pause")
    clock["now"] = at(0, 9, 20)
    await user_client.post(f"/api/focus-sessions/{first_id}/resume")
    clock["now"] = at(0, 9, 50)
    done = await user_client.post(f"/api/focus-sessions/{first_id}/finish")
    assert done.json()["actual_seconds"] == 2700

    # Tuesday: 15 planned, one external interruption, 15 actual minutes.
    clock["now"] = at(1, 9, 0)
    second = await user_client.post(
        "/api/focus-sessions",
        json={"task_id": task_a, "planned_minutes": 15},
    )
    second_id = second.json()["id"]
    clock["now"] = at(1, 9, 2)
    await user_client.post(
        f"/api/focus-sessions/{second_id}/interruptions",
        json={"category": "external"},
    )
    clock["now"] = at(1, 9, 15)
    await user_client.post(f"/api/focus-sessions/{second_id}/finish")

    # Wednesday: 20 planned, one break, abandoned after 5 minutes.
    clock["now"] = at(2, 9, 0)
    third = await user_client.post(
        "/api/focus-sessions",
        json={"task_id": task_b, "planned_minutes": 20},
    )
    third_id = third.json()["id"]
    clock["now"] = at(2, 9, 2)
    await user_client.post(
        f"/api/focus-sessions/{third_id}/interruptions",
        json={"category": "break"},
    )
    clock["now"] = at(2, 9, 5)
    abandoned = await user_client.post(
        f"/api/focus-sessions/{third_id}/abandon"
    )
    assert abandoned.json()["actual_seconds"] == 300

    # Complete task_a inside the target week; task_b stays unfinished.
    task_row = await db_session.get(Task, task_a)
    assert task_row is not None
    task_row.status = TaskStatus.COMPLETED
    task_row.completed_at = at(1, 15, 0)
    await db_session.commit()

    plan = DailyPlan(user_id=user.id, plan_date=week_start)
    db_session.add(plan)
    await db_session.flush()
    db_session.add_all(
        [
            DailyPlanItem(
                user_id=user.id,
                plan_id=plan.id,
                task_id=task_a,
                task_title="Draft report",
                planned_minutes=25,
                is_mit=True,
                sort_order=0,
            ),
            DailyPlanItem(
                user_id=user.id,
                plan_id=plan.id,
                task_id=task_b,
                task_title="Review notes",
                planned_minutes=20,
                is_mit=False,
                sort_order=1,
            ),
            DailyPlan(
                user_id=user.id,
                plan_date=week_start + timedelta(days=1),
                is_rest_day=True,
            ),
        ]
    )
    db_session.add_all(
        [
            Reflection(
                user_id=user.id,
                reflection_date=week_start,
                blockers="Waiting on feedback\nToo many meetings",
                distractions="Phone pings",
            ),
            Reflection(
                user_id=user.id,
                reflection_date=week_start + timedelta(days=1),
                blockers="waiting on feedback.",
                distractions="  Phone pings  ",
            ),
        ]
    )
    await db_session.commit()

    response = await user_client.get(
        "/api/reflections/weekly",
        params={"week_start": week_start.isoformat()},
    )
    assert response.status_code == 200
    body = response.json()

    assert body["week_start"] == week_start.isoformat()
    assert body["week_end"] == week_end.isoformat()

    focus = body["focus"]
    assert focus["completed_sessions"] == 2
    assert focus["abandoned_sessions"] == 1
    assert focus["planned_minutes"] == 40
    assert focus["actual_minutes"] == 60
    assert focus["interruptions_total"] == 3
    assert focus["interruptions_by_category"] == {
        "internal": 1,
        "external": 1,
        "break": 1,
        "other": 0,
    }

    tasks = body["tasks"]
    assert tasks == {
        "tasks_completed": 1,
        "days_planned": 1,
        "rest_days": 1,
        "planned_items": 2,
        "unfinished_items": 1,
        "mits_planned": 1,
        "mits_kept": 1,
    }
    assert body["reflections_count"] == 2

    assert body["recurring_obstacles"] == {
        "blockers": [{"text": "Waiting on feedback", "count": 2}],
        "distractions": [{"text": "Phone pings", "count": 2}],
    }

    assert body["task_time"] == [
        {
            "task_id": task_a,
            "task_title": "Draft report",
            "session_count": 2,
            "planned_minutes": 40,
            "actual_minutes": 60,
            "interruption_count": 2,
        }
    ]

    assert body["insights"] == [
        "Across 2 planned sessions, focus averaged 30 min against 20 min planned.",
        "Most interruptions were internal distractions (1 of 3).",
        '"Draft report" collected the most interruptions (2).',
        'Recurring blocker: "Waiting on feedback" appeared in 2 reflections.',
        'Recurring distraction: "Phone pings" appeared in 2 reflections.',
    ]


async def test_weekly_summary_empty_state_and_future_week_guard(
    user_client: AsyncClient,
) -> None:
    today = date.today()
    response = await user_client.get("/api/reflections/weekly")
    assert response.status_code == 200
    body = response.json()
    default_start = date.fromisoformat(body["week_start"])
    assert default_start.weekday() == 0
    assert default_start == today - timedelta(days=today.weekday())
    assert body["focus"] == {
        "completed_sessions": 0,
        "abandoned_sessions": 0,
        "planned_minutes": 0,
        "actual_minutes": 0,
        "interruptions_total": 0,
        "interruptions_by_category": {
            "internal": 0,
            "external": 0,
            "break": 0,
            "other": 0,
        },
    }
    assert body["tasks"]["tasks_completed"] == 0
    assert body["reflections_count"] == 0
    assert body["recurring_obstacles"] == {
        "blockers": [],
        "distractions": [],
    }
    assert body["task_time"] == []
    assert body["insights"] == ["Nothing logged for this week yet."]

    future = await user_client.get(
        "/api/reflections/weekly",
        params={"week_start": (today + timedelta(days=7)).isoformat()},
    )
    assert future.status_code == 422
    assert future.json()["detail"] == "week_start cannot be in the future."
