"""Momentum, freeze tokens, private streak, and Overview."""

from datetime import date, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DailyOutcome, Task
from app.models.enums import TaskStatus
from app.schemas.plan import PlanItemInput, PlanUpsert
from app.schemas.settings import CommitmentSettingsUpdate
from app.schemas.task import TaskCreate
from app.services import momentum as momentum_service
from app.services import plans as plan_service
from app.services import settings as settings_service
from app.services import tasks as task_service

pytestmark = pytest.mark.anyio


async def _task(
    session: AsyncSession,
    user_id: int,
    title: str,
    status: TaskStatus = TaskStatus.TODO,
) -> Task:
    return await task_service.create_task(
        session, user_id, TaskCreate(title=title, status=status)
    )


async def _enable_momentum(session: AsyncSession, user_id: int) -> None:
    await settings_service.update_commitment_settings(
        session,
        user_id,
        CommitmentSettingsUpdate(momentum_enabled=True),
    )


async def test_momentum_is_off_by_default(
    db_session: AsyncSession, user
) -> None:
    summary = await momentum_service.momentum_summary(
        db_session, user.id, today=date.today()
    )

    assert summary.enabled is False
    assert summary.streak == 0
    assert summary.freeze_bank == 0


async def test_completed_mit_keeps_the_streak(
    db_session: AsyncSession, user
) -> None:
    await _enable_momentum(db_session, user.id)
    yesterday = date.today() - timedelta(days=1)
    task = await _task(db_session, user.id, "Ship it", TaskStatus.COMPLETED)
    await plan_service.upsert_plan(
        db_session,
        user.id,
        yesterday,
        PlanUpsert(
            items=[PlanItemInput(task_id=task.id, is_mit=True)]
        ),
        today=yesterday,
    )

    summary = await momentum_service.momentum_summary(
        db_session, user.id, today=date.today()
    )

    assert summary.enabled is True
    assert summary.streak == 1
    assert summary.freeze_bank == 0
    assert summary.today_state == "no_plan"
    yesterday_dot = next(
        dot for dot in summary.days if dot.day == yesterday
    )
    assert yesterday_dot.state == "kept"


async def test_rest_day_keeps_the_streak(
    db_session: AsyncSession, user
) -> None:
    await _enable_momentum(db_session, user.id)
    yesterday = date.today() - timedelta(days=1)
    await plan_service.upsert_plan(
        db_session,
        user.id,
        yesterday,
        PlanUpsert(is_rest_day=True),
        today=yesterday,
    )

    summary = await momentum_service.momentum_summary(
        db_session, user.id, today=date.today()
    )

    assert summary.streak == 1
    assert summary.days[-2].state == "rest"


async def test_missed_mit_restarts_neutrally(
    db_session: AsyncSession, user
) -> None:
    await _enable_momentum(db_session, user.id)
    yesterday = date.today() - timedelta(days=1)
    task = await _task(db_session, user.id, "Not today")
    await plan_service.upsert_plan(
        db_session,
        user.id,
        yesterday,
        PlanUpsert(
            items=[PlanItemInput(task_id=task.id, is_mit=True)]
        ),
        today=yesterday,
    )

    summary = await momentum_service.momentum_summary(
        db_session, user.id, today=date.today()
    )

    assert summary.streak == 0
    assert summary.freeze_bank == 0
    assert summary.days[-2].state == "missed"


async def test_freeze_is_earned_and_applied_quietly(
    db_session: AsyncSession, user
) -> None:
    await _enable_momentum(db_session, user.id)
    today = date.today()
    first_day = today - timedelta(days=2)
    missed_day = today - timedelta(days=1)

    completed = [
        await _task(
            db_session, user.id, f"Done {index}", TaskStatus.COMPLETED
        )
        for index in range(5)
    ]
    await plan_service.upsert_plan(
        db_session,
        user.id,
        first_day,
        PlanUpsert(
            items=[
                PlanItemInput(task_id=task.id)
                for task in completed
            ]
        ),
        today=first_day,
    )

    unfinished = await _task(db_session, user.id, "Missed MIT")
    await plan_service.upsert_plan(
        db_session,
        user.id,
        missed_day,
        PlanUpsert(
            items=[PlanItemInput(task_id=unfinished.id, is_mit=True)]
        ),
        today=missed_day,
    )

    summary = await momentum_service.momentum_summary(
        db_session, user.id, today=today
    )

    assert summary.freeze_bank == 0
    assert summary.streak == 1
    assert summary.days[-2].state == "freeze"


async def test_freeze_bank_is_capped_at_three(
    db_session: AsyncSession, user
) -> None:
    await _enable_momentum(db_session, user.id)
    yesterday = date.today() - timedelta(days=1)
    completed = [
        await _task(
            db_session, user.id, f"Done {index}", TaskStatus.COMPLETED
        )
        for index in range(20)
    ]
    await plan_service.upsert_plan(
        db_session,
        user.id,
        yesterday,
        PlanUpsert(
            items=[
                PlanItemInput(
                    task_id=task.id, is_mit=index == 0
                )
                for index, task in enumerate(completed)
            ]
        ),
        today=yesterday,
    )

    summary = await momentum_service.momentum_summary(
        db_session, user.id, today=date.today()
    )

    assert summary.freeze_bank == 3


async def test_disabling_keeps_history(
    db_session: AsyncSession, user
) -> None:
    await _enable_momentum(db_session, user.id)
    yesterday = date.today() - timedelta(days=1)
    task = await _task(db_session, user.id, "Done", TaskStatus.COMPLETED)
    await plan_service.upsert_plan(
        db_session,
        user.id,
        yesterday,
        PlanUpsert(
            items=[PlanItemInput(task_id=task.id, is_mit=True)]
        ),
        today=yesterday,
    )
    await momentum_service.momentum_summary(
        db_session, user.id, today=date.today()
    )

    await settings_service.update_commitment_settings(
        db_session,
        user.id,
        CommitmentSettingsUpdate(momentum_enabled=False),
    )
    hidden = await momentum_service.momentum_summary(
        db_session, user.id, today=date.today()
    )
    assert hidden.enabled is False
    assert hidden.streak == 0

    stored = await db_session.scalar(
        select(func.count(DailyOutcome.id)).where(
            DailyOutcome.user_id == user.id
        )
    )
    assert stored == 1

    await _enable_momentum(db_session, user.id)
    resumed = await momentum_service.momentum_summary(
        db_session, user.id, today=date.today()
    )
    assert resumed.streak == 1


async def test_overview_reports_plain_stats(
    user_client: AsyncClient,
) -> None:
    await user_client.patch(
        "/api/settings/commitment", json={"momentum_enabled": True}
    )
    mit = await user_client.post(
        "/api/tasks",
        json={
            "title": "MIT",
            "status": "Completed",
            "estimated_minutes": 30,
        },
    )
    other = await user_client.post(
        "/api/tasks", json={"title": "Other", "estimated_minutes": 45}
    )
    await user_client.put(
        f"/api/plans/{date.today().isoformat()}",
        json={
            "items": [
                {
                    "task_id": mit.json()["id"],
                    "planned_minutes": 30,
                    "is_mit": True,
                },
                {"task_id": other.json()["id"], "planned_minutes": 45},
            ]
        },
    )

    response = await user_client.get("/api/overview", params={"period_days": 7})

    assert response.status_code == 200
    body = response.json()
    assert body["period_days"] == 7
    assert body["stats"]["mits_kept"] == 1
    assert body["stats"]["mits_planned"] == 1
    assert body["stats"]["tasks_completed"] == 1
    assert body["stats"]["focus_minutes"] == 0
    assert body["stats"]["plan_follow_through"] == 50
    assert body["recent_plans"][0]["plan_date"] == date.today().isoformat()
    assert body["recent_plans"][0]["mit_completed"] is True
    assert body["momentum"]["enabled"] is True
    assert body["momentum"]["streak"] == 1
