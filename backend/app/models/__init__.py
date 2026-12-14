"""SQLAlchemy model package.

Importing this module registers every model on `Base.metadata`, which Alembic
uses for autogeneration and tests use for schema creation.
"""

from app.models.project import Project
from app.models.session import Session
from app.models.task import Task
from app.models.user import User

__all__ = ["Project", "Session", "Task", "User"]
