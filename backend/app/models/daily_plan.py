"""Daily plan and plan-item models."""

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.task import Task
    from app.models.user import User


class DailyPlan(Base):
    """One plan per account and date."""

    __tablename__ = "daily_plans"
    __table_args__ = (
        UniqueConstraint("user_id", "plan_date", name="uq_daily_plans_user_date"),
        Index("ix_daily_plans_user_id_plan_date", "user_id", "plan_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    plan_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    is_rest_day: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="daily_plans")
    items: Mapped[list["DailyPlanItem"]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="DailyPlanItem.sort_order",
    )


class DailyPlanItem(Base):
    """A snapshot of a task chosen for a day's plan."""

    __tablename__ = "daily_plan_items"
    __table_args__ = (
        CheckConstraint(
            "length(trim(task_title)) > 0", name="task_title_not_empty"
        ),
        CheckConstraint(
            "planned_minutes IS NULL OR planned_minutes > 0",
            name="planned_minutes_positive",
        ),
        CheckConstraint("sort_order >= 0", name="sort_order_non_negative"),
        Index("ix_daily_plan_items_plan_id", "plan_id"),
        Index("ix_daily_plan_items_task_id", "task_id"),
        Index("ix_daily_plan_items_user_id", "user_id"),
        # A task appears at most once in a plan.
        Index(
            "uq_daily_plan_items_plan_task",
            "plan_id",
            "task_id",
            unique=True,
            postgresql_where=text("task_id IS NOT NULL"),
        ),
        # Exactly zero or one MIT per plan; choosing another moves the badge.
        Index(
            "uq_daily_plan_items_one_mit",
            "plan_id",
            unique=True,
            postgresql_where=text("is_mit"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    plan_id: Mapped[int] = mapped_column(
        ForeignKey("daily_plans.id", ondelete="CASCADE"), nullable=False
    )
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True
    )
    task_title: Mapped[str] = mapped_column(String(200), nullable=False)
    planned_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_mit: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    plan: Mapped["DailyPlan"] = relationship(back_populates="items")
    task: Mapped["Task | None"] = relationship(back_populates="plan_items")
