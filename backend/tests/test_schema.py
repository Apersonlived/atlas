"""Schema invariants that must match the SRS."""

from app.models import (
    DailyPlanItem,
    DailyOutcome,
    FocusInterruption,
    FocusSession,
    Project,
    Reflection,
    Task,
)
from app.models.enums import (
    DailyOutcomeState,
    FocusInterruptionCategory,
    FocusSessionStatus,
    Priority,
    ProjectStatus,
    TaskStatus,
)


def test_project_enums_use_srs_labels() -> None:
    assert Project.__table__.c.status.type.enums == [
        status.value for status in ProjectStatus
    ]
    assert Project.__table__.c.priority.type.enums == [
        priority.value for priority in Priority
    ]


def test_task_enums_use_srs_labels() -> None:
    assert Task.__table__.c.status.type.enums == [
        status.value for status in TaskStatus
    ]


def test_outcome_enum_values() -> None:
    assert DailyOutcome.__table__.c.state.type.enums == [
        state.value for state in DailyOutcomeState
    ]


def test_deletion_policies() -> None:
    project_fk = next(iter(Task.__table__.c.project_id.foreign_keys))
    parent_fk = next(iter(Task.__table__.c.parent_task_id.foreign_keys))
    user_fk = next(iter(Task.__table__.c.user_id.foreign_keys))
    plan_fk = next(iter(DailyPlanItem.__table__.c.plan_id.foreign_keys))
    plan_task_fk = next(iter(DailyPlanItem.__table__.c.task_id.foreign_keys))

    assert project_fk.ondelete == "SET NULL"
    assert parent_fk.ondelete == "CASCADE"
    assert user_fk.ondelete == "CASCADE"
    assert plan_fk.ondelete == "CASCADE"
    assert plan_task_fk.ondelete == "SET NULL"


def test_tasks_have_no_database_default_for_completed_at() -> None:
    assert Task.__table__.c.completed_at.default is None


def test_focus_and_reflection_enums_and_deletion_policies() -> None:
    assert FocusSession.__table__.c.status.type.enums == [
        status.value for status in FocusSessionStatus
    ]
    assert FocusInterruption.__table__.c.category.type.enums == [
        category.value for category in FocusInterruptionCategory
    ]

    focus_task_fk = next(iter(FocusSession.__table__.c.task_id.foreign_keys))
    focus_user_fk = next(iter(FocusSession.__table__.c.user_id.foreign_keys))
    interruption_session_fk = next(
        iter(FocusInterruption.__table__.c.session_id.foreign_keys)
    )
    reflection_user_fk = next(iter(Reflection.__table__.c.user_id.foreign_keys))

    assert focus_task_fk.ondelete == "SET NULL"
    assert focus_user_fk.ondelete == "CASCADE"
    assert interruption_session_fk.ondelete == "CASCADE"
    assert reflection_user_fk.ondelete == "CASCADE"
