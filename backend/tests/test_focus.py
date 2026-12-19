"""Focus session lifecycle and interruption tests."""

from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.services import focus as focus_service

pytestmark = pytest.mark.anyio

BASE_TIME = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch):
    """Control the service clock so pause math is deterministic."""

    state = {"now": BASE_TIME}
    monkeypatch.setattr(focus_service, "_now", lambda: state["now"])
    return state


async def _task(client: AsyncClient, title: str = "Write section one") -> int:
    response = await client.post("/api/tasks", json={"title": title})
    assert response.status_code == 201
    return response.json()["id"]


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value)


async def test_start_requires_owned_task_and_one_open_session(
    user_client: AsyncClient,
    other_user: User,
    set_user,
    clock,
    db_session: AsyncSession,
) -> None:
    task_id = await _task(user_client)

    missing = await user_client.post("/api/focus-sessions", json={})
    assert missing.status_code == 422

    bad_plan = await user_client.post(
        "/api/focus-sessions",
        json={"task_id": task_id, "planned_minutes": 0},
    )
    assert bad_plan.status_code == 422

    started = await user_client.post(
        "/api/focus-sessions",
        json={"task_id": task_id, "planned_minutes": 25},
    )
    assert started.status_code == 201
    body = started.json()
    assert body["task_id"] == task_id
    assert body["task_title"] == "Write section one"
    assert body["planned_minutes"] == 25
    assert body["status"] == "active"
    assert _parse(body["started_at"]) == BASE_TIME
    assert body["elapsed_seconds"] == 0
    assert body["remaining_seconds"] == 1500
    assert body["interruptions"] == []

    conflict = await user_client.post(
        "/api/focus-sessions", json={"task_id": task_id}
    )
    assert conflict.status_code == 409
    assert "already have an active focus session" in conflict.json()["detail"]
    assert conflict.json()["active_session"]["id"] == body["id"]

    # Another account cannot see or use the first account's session or task.
    set_user(other_user)
    own_task = await _task(user_client, "Other account task")
    unknown_task = await user_client.post(
        "/api/focus-sessions", json={"task_id": task_id}
    )
    assert unknown_task.status_code == 404
    assert (
        await user_client.get(f"/api/focus-sessions/{body['id']}")
    ).status_code == 404
    assert (
        await user_client.post(f"/api/focus-sessions/{body['id']}/pause")
    ).status_code == 404
    assert (await user_client.get("/api/focus-sessions")).json() == []

    # Each account may hold its own open session.
    other_started = await user_client.post(
        "/api/focus-sessions", json={"task_id": own_task}
    )
    assert other_started.status_code == 201


async def test_pause_resume_finish_excludes_paused_time(
    user_client: AsyncClient, clock
) -> None:
    task_id = await _task(user_client)
    started = await user_client.post(
        "/api/focus-sessions",
        json={"task_id": task_id, "planned_minutes": 45},
    )
    session_id = started.json()["id"]

    clock["now"] = BASE_TIME + timedelta(minutes=10)
    paused = await user_client.post(f"/api/focus-sessions/{session_id}/pause")
    assert paused.status_code == 200
    paused_body = paused.json()
    assert paused_body["status"] == "paused"
    assert paused_body["paused_seconds"] == 0
    assert paused_body["elapsed_seconds"] == 600
    assert paused_body["remaining_seconds"] == 2100
    assert _parse(paused_body["paused_at"]) == clock["now"]

    # Paused time does not advance elapsed focus time.
    clock["now"] = BASE_TIME + timedelta(minutes=15)
    active_now = await user_client.get("/api/focus-sessions/active")
    assert active_now.status_code == 200
    assert active_now.json()["id"] == session_id
    assert active_now.json()["status"] == "paused"
    assert active_now.json()["elapsed_seconds"] == 600

    paused_again = await user_client.post(
        f"/api/focus-sessions/{session_id}/pause"
    )
    assert paused_again.status_code == 409

    resumed = await user_client.post(f"/api/focus-sessions/{session_id}/resume")
    assert resumed.status_code == 200
    resumed_body = resumed.json()
    assert resumed_body["status"] == "active"
    assert resumed_body["paused_seconds"] == 300
    assert resumed_body["paused_at"] is None
    assert resumed_body["elapsed_seconds"] == 600

    resume_again = await user_client.post(
        f"/api/focus-sessions/{session_id}/resume"
    )
    assert resume_again.status_code == 409

    clock["now"] = BASE_TIME + timedelta(minutes=35)
    finished = await user_client.post(
        f"/api/focus-sessions/{session_id}/finish",
        json={"note": "  Good progress  "},
    )
    assert finished.status_code == 200
    body = finished.json()
    assert body["status"] == "completed"
    assert body["ended_at"] is not None
    assert _parse(body["ended_at"]) == clock["now"]
    assert body["paused_seconds"] == 300
    assert body["actual_seconds"] == 1800
    assert body["elapsed_seconds"] == 1800
    assert body["remaining_seconds"] == 900
    assert body["closing_note"] == "Good progress"

    assert (await user_client.get("/api/focus-sessions/active")).json() is None
    assert (
        await user_client.post(f"/api/focus-sessions/{session_id}/finish")
    ).status_code == 409
    assert (
        await user_client.post(f"/api/focus-sessions/{session_id}/pause")
    ).status_code == 409

    history = await user_client.get(
        "/api/focus-sessions", params={"status": "completed"}
    )
    assert history.status_code == 200
    assert [row["id"] for row in history.json()] == [session_id]


async def test_finish_while_paused_and_blank_body(
    user_client: AsyncClient, clock
) -> None:
    task_id = await _task(user_client)
    started = await user_client.post(
        "/api/focus-sessions",
        json={"task_id": task_id, "planned_minutes": 10},
    )
    session_id = started.json()["id"]

    clock["now"] = BASE_TIME + timedelta(minutes=5)
    await user_client.post(f"/api/focus-sessions/{session_id}/pause")

    clock["now"] = BASE_TIME + timedelta(minutes=15)
    finished = await user_client.post(f"/api/focus-sessions/{session_id}/finish")
    assert finished.status_code == 200
    body = finished.json()
    assert body["status"] == "completed"
    assert body["actual_seconds"] == 300
    assert body["paused_seconds"] == 600
    assert body["closing_note"] is None
    assert body["remaining_seconds"] == 300
    assert body["paused_at"] is None


async def test_abandon_frees_the_account_to_start_another(
    user_client: AsyncClient, clock
) -> None:
    task_id = await _task(user_client)
    started = await user_client.post(
        "/api/focus-sessions", json={"task_id": task_id}
    )
    session_id = started.json()["id"]
    assert started.json()["planned_minutes"] is None
    assert started.json()["remaining_seconds"] is None

    clock["now"] = BASE_TIME + timedelta(minutes=12)
    abandoned = await user_client.post(
        f"/api/focus-sessions/{session_id}/abandon",
        json={"note": "  Interrupted by a call  "},
    )
    assert abandoned.status_code == 200
    body = abandoned.json()
    assert body["status"] == "abandoned"
    assert body["actual_seconds"] == 720
    assert body["closing_note"] == "Interrupted by a call"
    assert (await user_client.get("/api/focus-sessions/active")).json() is None

    clock["now"] = BASE_TIME + timedelta(minutes=20)
    second = await user_client.post(
        "/api/focus-sessions", json={"task_id": task_id}
    )
    assert second.status_code == 201
    assert second.json()["id"] != session_id

    too_long = await user_client.post(
        f"/api/focus-sessions/{session_id}/finish",
        json={"note": "x" * 2001},
    )
    assert too_long.status_code == 422


async def test_interruptions_while_open_and_blocked_after_finish(
    user_client: AsyncClient,
    user: User,
    other_user: User,
    set_user,
    clock,
) -> None:
    task_id = await _task(user_client)
    started = await user_client.post(
        "/api/focus-sessions", json={"task_id": task_id}
    )
    session_id = started.json()["id"]

    first = await user_client.post(
        f"/api/focus-sessions/{session_id}/interruptions",
        json={"category": "internal", "note": "  Checked messages  "},
    )
    assert first.status_code == 201
    assert first.json()["category"] == "internal"
    assert first.json()["note"] == "Checked messages"
    assert first.json()["session_id"] == session_id

    await user_client.post(f"/api/focus-sessions/{session_id}/pause")
    second = await user_client.post(
        f"/api/focus-sessions/{session_id}/interruptions",
        json={"category": "break", "note": "   "},
    )
    assert second.status_code == 201
    assert second.json()["note"] is None

    invalid = await user_client.post(
        f"/api/focus-sessions/{session_id}/interruptions",
        json={"category": "meeting"},
    )
    assert invalid.status_code == 422
    missing = await user_client.post(
        f"/api/focus-sessions/{session_id}/interruptions", json={}
    )
    assert missing.status_code == 422

    listed = await user_client.get(
        f"/api/focus-sessions/{session_id}/interruptions"
    )
    assert listed.status_code == 200
    assert [row["category"] for row in listed.json()] == ["internal", "break"]

    detail = await user_client.get(f"/api/focus-sessions/{session_id}")
    assert detail.status_code == 200
    assert [row["id"] for row in detail.json()["interruptions"]] == [
        first.json()["id"],
        second.json()["id"],
    ]

    # Other accounts cannot read or add interruptions to this session.
    set_user(other_user)
    assert (
        await user_client.get(
            f"/api/focus-sessions/{session_id}/interruptions"
        )
    ).status_code == 404
    assert (
        await user_client.post(
            f"/api/focus-sessions/{session_id}/interruptions",
            json={"category": "external"},
        )
    ).status_code == 404

    set_user(user)
    finished = await user_client.post(
        f"/api/focus-sessions/{session_id}/finish"
    )
    assert finished.status_code == 200

    late = await user_client.post(
        f"/api/focus-sessions/{session_id}/interruptions",
        json={"category": "external"},
    )
    assert late.status_code == 409


async def test_deleting_task_keeps_session_history_with_snapshot(
    user_client: AsyncClient, clock
) -> None:
    task_id = await _task(user_client, "Temporary task")
    started = await user_client.post(
        "/api/focus-sessions", json={"task_id": task_id}
    )
    session_id = started.json()["id"]

    deleted = await user_client.delete(f"/api/tasks/{task_id}")
    assert deleted.status_code == 204

    detail = await user_client.get(f"/api/focus-sessions/{session_id}")
    assert detail.status_code == 200
    assert detail.json()["task_id"] is None
    assert detail.json()["task_title"] == "Temporary task"

    clock["now"] = BASE_TIME + timedelta(minutes=3)
    finished = await user_client.post(f"/api/focus-sessions/{session_id}/finish")
    assert finished.status_code == 200
    assert finished.json()["actual_seconds"] == 180


async def test_overtime_starts_after_planned_time_and_is_logged_on_finish(
    user_client: AsyncClient, clock
) -> None:
    task_id = await _task(user_client, "Overtime task")
    started = await user_client.post(
        "/api/focus-sessions",
        json={"task_id": task_id, "planned_minutes": 10},
    )
    assert started.status_code == 201
    session_id = started.json()["id"]
    assert started.json()["overtime_seconds"] == 0

    clock["now"] = BASE_TIME + timedelta(minutes=6)
    early = await user_client.get(f"/api/focus-sessions/{session_id}")
    assert early.status_code == 200
    assert early.json()["elapsed_seconds"] == 360
    assert early.json()["remaining_seconds"] == 240
    assert early.json()["overtime_seconds"] == 0

    # The countdown stops at zero; elapsed focus keeps accumulating as overtime.
    clock["now"] = BASE_TIME + timedelta(minutes=13, seconds=5)
    over = await user_client.get("/api/focus-sessions/active")
    assert over.status_code == 200
    body = over.json()
    assert body["status"] == "active"
    assert body["elapsed_seconds"] == 785
    assert body["remaining_seconds"] == 0
    assert body["overtime_seconds"] == 185

    clock["now"] = BASE_TIME + timedelta(minutes=13, seconds=30)
    finished = await user_client.post(
        f"/api/focus-sessions/{session_id}/finish"
    )
    assert finished.status_code == 200
    summary = finished.json()
    assert summary["status"] == "completed"
    assert summary["actual_seconds"] == 810
    assert summary["remaining_seconds"] == 0
    assert summary["overtime_seconds"] == 210

    open_ended = await user_client.post(
        "/api/focus-sessions", json={"task_id": task_id}
    )
    assert open_ended.status_code == 201
    assert open_ended.json()["remaining_seconds"] is None
    assert open_ended.json()["overtime_seconds"] is None


async def test_overview_reports_focus_minutes_and_project_bars(
    user_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = {"now": datetime.now(UTC) - timedelta(minutes=40)}

    def clock_now() -> datetime:
        return state["now"]

    monkeypatch.setattr(focus_service, "_now", clock_now)

    first_project = (
        await user_client.post("/api/projects", json={"title": "Zine"})
    ).json()["id"]
    second_project = (
        await user_client.post("/api/projects", json={"title": "Garden"})
    ).json()["id"]
    first_task = (
        await user_client.post(
            "/api/tasks",
            json={"title": "Ink pages", "project_id": first_project},
        )
    ).json()["id"]
    second_task = (
        await user_client.post(
            "/api/tasks",
            json={"title": "Prune roses", "project_id": second_project},
        )
    ).json()["id"]
    standalone_task = (
        await user_client.post("/api/tasks", json={"title": "Tidy desk"})
    ).json()["id"]

    async def run(task_id: int, seconds: int, finish: bool = True) -> None:
        started = await user_client.post(
            "/api/focus-sessions", json={"task_id": task_id}
        )
        assert started.status_code == 201
        state["now"] = state["now"] + timedelta(seconds=seconds)
        action = "finish" if finish else "abandon"
        ended = await user_client.post(
            f"/api/focus-sessions/{started.json()['id']}/{action}"
        )
        assert ended.status_code == 200

    await run(first_task, 600)
    state["now"] = state["now"] + timedelta(seconds=1)
    await run(first_task, 600)
    state["now"] = state["now"] + timedelta(seconds=1)
    await run(second_task, 300)
    state["now"] = state["now"] + timedelta(seconds=1)
    await run(standalone_task, 180)
    state["now"] = state["now"] + timedelta(seconds=1)
    await run(second_task, 900, finish=False)

    response = await user_client.get("/api/overview", params={"period_days": 7})
    assert response.status_code == 200
    body = response.json()
    assert body["stats"]["focus_minutes"] == 28
    assert body["focus_by_project"] == [
        {"project_id": first_project, "project_title": "Zine", "minutes": 20},
        {"project_id": second_project, "project_title": "Garden", "minutes": 5},
    ]
