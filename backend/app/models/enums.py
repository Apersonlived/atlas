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


class DailyOutcomeState(str, Enum):
    """Derived momentum state for a single date."""

    KEPT = "kept"
    REST = "rest"
    FREEZE = "freeze"
    MISSED = "missed"
    NEUTRAL = "neutral"


class IdeaStatus(str, Enum):
    """Lifecycle of an Idea Inbox entry."""

    PARKED = "parked"
    PROMOTED = "promoted"
    DISCARDED = "discarded"


class FocusSessionStatus(str, Enum):
    """Lifecycle of a focus session."""

    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class FocusInterruptionCategory(str, Enum):
    """What pulled the user away during a focus session."""

    INTERNAL = "internal"
    EXTERNAL = "external"
    BREAK = "break"
    OTHER = "other"


def enum_values(enum_class: type[Enum]) -> list[str]:
    """Return member values so the database stores the SRS labels."""

    return [member.value for member in enum_class]

