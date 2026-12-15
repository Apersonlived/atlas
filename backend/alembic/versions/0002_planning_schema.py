"""Milestone 2 planning schema: plans, plan items, outcomes, settings.

Revision ID: 0002_planning_schema
Revises: 0001_initial_schema
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_planning_schema"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

daily_outcome_state = postgresql.ENUM(
    "kept",
    "rest",
    "freeze",
    "missed",
    "neutral",
    name="daily_outcome_state",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    daily_outcome_state.create(bind, checkfirst=True)

    op.create_table(
        "commitment_settings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column(
            "active_project_limit",
            sa.Integer(),
            server_default=sa.text("3"),
            nullable=False,
        ),
        sa.Column(
            "daily_capacity_minutes",
            sa.Integer(),
            server_default=sa.text("180"),
            nullable=False,
        ),
        sa.Column(
            "momentum_enabled",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "active_project_limit > 0",
            name="ck_commitment_settings_active_project_limit_positive",
        ),
        sa.CheckConstraint(
            "daily_capacity_minutes > 0",
            name="ck_commitment_settings_daily_capacity_minutes_positive",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_commitment_settings_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_commitment_settings"),
    )
    op.create_index(
        "ix_commitment_settings_user_id",
        "commitment_settings",
        ["user_id"],
        unique=True,
    )

    op.create_table(
        "daily_plans",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("plan_date", sa.Date(), nullable=False),
        sa.Column(
            "is_rest_day",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_daily_plans_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_daily_plans"),
        sa.UniqueConstraint(
            "user_id", "plan_date", name="uq_daily_plans_user_date"
        ),
    )
    op.create_index("ix_daily_plans_user_id", "daily_plans", ["user_id"])
    op.create_index("ix_daily_plans_plan_date", "daily_plans", ["plan_date"])
    op.create_index(
        "ix_daily_plans_user_id_plan_date",
        "daily_plans",
        ["user_id", "plan_date"],
    )

    op.create_table(
        "daily_plan_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("plan_id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=True),
        sa.Column("task_title", sa.String(length=200), nullable=False),
        sa.Column("planned_minutes", sa.Integer(), nullable=True),
        sa.Column(
            "is_mit",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "sort_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(trim(task_title)) > 0",
            name="ck_daily_plan_items_task_title_not_empty",
        ),
        sa.CheckConstraint(
            "planned_minutes IS NULL OR planned_minutes > 0",
            name="ck_daily_plan_items_planned_minutes_positive",
        ),
        sa.CheckConstraint(
            "sort_order >= 0",
            name="ck_daily_plan_items_sort_order_non_negative",
        ),
        sa.ForeignKeyConstraint(
            ["plan_id"],
            ["daily_plans.id"],
            name="fk_daily_plan_items_plan_id_daily_plans",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["task_id"],
            ["tasks.id"],
            name="fk_daily_plan_items_task_id_tasks",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_daily_plan_items_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_daily_plan_items"),
    )
    op.create_index(
        "ix_daily_plan_items_plan_id", "daily_plan_items", ["plan_id"]
    )
    op.create_index(
        "ix_daily_plan_items_task_id", "daily_plan_items", ["task_id"]
    )
    op.create_index(
        "ix_daily_plan_items_user_id", "daily_plan_items", ["user_id"]
    )
    op.create_index(
        "uq_daily_plan_items_plan_task",
        "daily_plan_items",
        ["plan_id", "task_id"],
        unique=True,
        postgresql_where=sa.text("task_id IS NOT NULL"),
    )
    op.create_index(
        "uq_daily_plan_items_one_mit",
        "daily_plan_items",
        ["plan_id"],
        unique=True,
        postgresql_where=sa.text("is_mit"),
    )

    op.create_table(
        "daily_outcomes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("outcome_date", sa.Date(), nullable=False),
        sa.Column("state", daily_outcome_state, nullable=False),
        sa.Column(
            "freezes_earned",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "freezes_used",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "freezes_earned >= 0",
            name="ck_daily_outcomes_freezes_earned_non_negative",
        ),
        sa.CheckConstraint(
            "freezes_used >= 0",
            name="ck_daily_outcomes_freezes_used_non_negative",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_daily_outcomes_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_daily_outcomes"),
        sa.UniqueConstraint(
            "user_id", "outcome_date", name="uq_daily_outcomes_user_date"
        ),
    )
    op.create_index(
        "ix_daily_outcomes_user_id", "daily_outcomes", ["user_id"]
    )
    op.create_index(
        "ix_daily_outcomes_outcome_date", "daily_outcomes", ["outcome_date"]
    )
    op.create_index(
        "ix_daily_outcomes_user_id_outcome_date",
        "daily_outcomes",
        ["user_id", "outcome_date"],
    )

    op.create_index(
        "ix_tasks_user_id_parent_task_id",
        "tasks",
        ["user_id", "parent_task_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_tasks_user_id_parent_task_id", table_name="tasks")

    op.drop_index(
        "ix_daily_outcomes_user_id_outcome_date",
        table_name="daily_outcomes",
    )
    op.drop_index("ix_daily_outcomes_outcome_date", table_name="daily_outcomes")
    op.drop_index("ix_daily_outcomes_user_id", table_name="daily_outcomes")
    op.drop_table("daily_outcomes")

    op.drop_index(
        "uq_daily_plan_items_one_mit", table_name="daily_plan_items"
    )
    op.drop_index(
        "uq_daily_plan_items_plan_task", table_name="daily_plan_items"
    )
    op.drop_index("ix_daily_plan_items_user_id", table_name="daily_plan_items")
    op.drop_index("ix_daily_plan_items_task_id", table_name="daily_plan_items")
    op.drop_index("ix_daily_plan_items_plan_id", table_name="daily_plan_items")
    op.drop_table("daily_plan_items")

    op.drop_index(
        "ix_daily_plans_user_id_plan_date", table_name="daily_plans"
    )
    op.drop_index("ix_daily_plans_plan_date", table_name="daily_plans")
    op.drop_index("ix_daily_plans_user_id", table_name="daily_plans")
    op.drop_table("daily_plans")

    op.drop_index(
        "ix_commitment_settings_user_id", table_name="commitment_settings"
    )
    op.drop_table("commitment_settings")

    bind = op.get_bind()
    daily_outcome_state.drop(bind, checkfirst=True)
