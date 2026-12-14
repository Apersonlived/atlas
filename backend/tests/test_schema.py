"""Schema invariants that must match the SRS."""

from app.models import Project, Task
from app.models.enums import Priority, ProjectStatus, TaskStatus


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


def test_deletion_policies() -> None:
    project_fk = next(iter(Task.__table__.c.project_id.foreign_keys))
    parent_fk = next(iter(Task.__table__.c.parent_task_id.foreign_keys))
    user_fk = next(iter(Task.__table__.c.user_id.foreign_keys))

    assert project_fk.ondelete == "SET NULL"
    assert parent_fk.ondelete == "CASCADE"
    assert user_fk.ondelete == "CASCADE"


def test_tasks_have_no_database_default_for_completed_at() -> None:
    assert Task.__table__.c.completed_at.default is None
