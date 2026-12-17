"""Schema invariants that must match the SRS."""

from app.models import (
    CalendarEvent,
    CalendarFeed,
    DailyPlanItem,
    DailyOutcome,
    FocusInterruption,
    FocusSession,
    NotificationLog,
    NotificationSettings,
    Project,
    Reflection,
    Task,
)
from app.models.enums import (
    DailyOutcomeState,
    FocusInterruptionCategory,
    FocusSessionStatus,
    NotificationChannel,
    NotificationEventType,
    NotificationStatus,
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


def test_calendar_and_notification_schema_invariants() -> None:
    assert NotificationSettings.__table__.c.channel.type.enums == [
        channel.value for channel in NotificationChannel
    ]
    assert NotificationLog.__table__.c.event_type.type.enums == [
        event.value for event in NotificationEventType
    ]
    assert NotificationLog.__table__.c.status.type.enums == [
        status.value for status in NotificationStatus
    ]

    feed_user_fk = next(iter(CalendarFeed.__table__.c.user_id.foreign_keys))
    event_user_fk = next(
        iter(CalendarEvent.__table__.c.user_id.foreign_keys)
    )
    settings_user_fk = next(
        iter(NotificationSettings.__table__.c.user_id.foreign_keys)
    )
    log_user_fk = next(
        iter(NotificationLog.__table__.c.user_id.foreign_keys)
    )
    assert feed_user_fk.ondelete == "CASCADE"
    assert event_user_fk.ondelete == "CASCADE"
    assert settings_user_fk.ondelete == "CASCADE"
    assert log_user_fk.ondelete == "CASCADE"

    assert CalendarFeed.__table__.c.token_nonce.nullable is True
    assert Task.__table__.c.reminder_enabled.default.arg is False
    assert Task.__table__.c.reminder_at.default is None
    assert Task.__table__.c.reminder_at.nullable is True
