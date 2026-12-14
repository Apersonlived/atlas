"""Shared enums for project and task fields."""

from enum import Enum


class ProjectStatus(str, Enum):
    PLANNED = "Planned"
    ACTIVE = "Active"
    ON_HOLD = "On Hold"
    COMPLETED = "Completed"
    ARCHIVED = "Archived"


class TaskStatus(str, Enum):
    TODO = "Todo"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class Priority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


def enum_values(enum_class: type[Enum]) -> list[str]:
    """Return member values so the database stores the SRS labels."""

    return [member.value for member in enum_class]

