"""Milestone 4 focus and reflection schema.

Revision ID: 0004_focus_reflection_schema
Revises: 0003_ideas_inbox
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_focus_reflection_schema"
down_revision: str | None = "0003_ideas_inbox"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

focus_session_status = postgresql.ENUM(
    "active",
    "paused",
    "completed",
    "abandoned",
    name="focus_session_status",
    create_type=False,
)

focus_interruption_category = postgresql.ENUM(
    "internal",
    "external",
    "break",
    "other",
    name="focus_interruption_category",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    focus_session_status.create(bind, checkfirst=True)
    focus_interruption_category.create(bind, checkfirst=True)

    op.create_table(
        "focus_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=True),
        sa.Column("task_title", sa.String(length=200), nullable=False),
        sa.Column("planned_minutes", sa.Integer(), nullable=True),
        sa.Column(
            "status",
            focus_session_status,
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("paused_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "paused_seconds",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("actual_seconds", sa.Integer(), nullable=True),
        sa.Column("closing_note", sa.Text(), nullable=True),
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
            name="ck_focus_sessions_task_title_not_empty",
        ),
        sa.CheckConstraint(
            "planned_minutes IS NULL OR planned_minutes > 0",
            name="ck_focus_sessions_planned_minutes_positive",
        ),
        sa.CheckConstraint(
            "paused_seconds >= 0",
            name="ck_focus_sessions_paused_seconds_non_negative",
        ),
        sa.CheckConstraint(
            "actual_seconds IS NULL OR actual_seconds >= 0",
            name="ck_focus_sessions_actual_seconds_non_negative",
        ),
        sa.CheckConstraint(
            "ended_at IS NULL OR ended_at >= started_at",
            name="ck_focus_sessions_ended_after_started",
        ),
        sa.CheckConstraint(
            "("
            "status::text = 'active' AND ended_at IS NULL "
            "AND actual_seconds IS NULL AND paused_at IS NULL"
            ") OR ("
            "status::text = 'paused' AND ended_at IS NULL "
            "AND actual_seconds IS NULL AND paused_at IS NOT NULL"
            ") OR ("
            "status::text IN ('completed', 'abandoned') "
            "AND ended_at IS NOT NULL AND actual_seconds IS NOT NULL "
            "AND paused_at IS NULL"
            ")",
            name="ck_focus_sessions_status_consistent",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_focus_sessions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["task_id"],
            ["tasks.id"],
            name="fk_focus_sessions_task_id_tasks",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_focus_sessions"),
    )
    op.create_index("ix_focus_sessions_user_id", "focus_sessions", ["user_id"])
    op.create_index("ix_focus_sessions_task_id", "focus_sessions", ["task_id"])
    op.create_index(
        "ix_focus_sessions_user_id_started_at",
        "focus_sessions",
        ["user_id", "started_at"],
    )
    op.create_index(
        "uq_focus_sessions_one_open_per_user",
        "focus_sessions",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('active', 'paused')"),
    )

    op.create_table(
        "focus_interruptions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("category", focus_interruption_category, nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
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
            name="fk_focus_interruptions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["focus_sessions.id"],
            name="fk_focus_interruptions_session_id_focus_sessions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_focus_interruptions"),
    )
    op.create_index(
        "ix_focus_interruptions_user_id", "focus_interruptions", ["user_id"]
    )
    op.create_index(
        "ix_focus_interruptions_session_id",
        "focus_interruptions",
        ["session_id"],
    )

    op.create_table(
        "reflections",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("reflection_date", sa.Date(), nullable=False),
        sa.Column("completed_work", sa.Text(), nullable=True),
        sa.Column("blockers", sa.Text(), nullable=True),
        sa.Column("distractions", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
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
            name="fk_reflections_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_reflections"),
        sa.UniqueConstraint(
            "user_id",
            "reflection_date",
            name="uq_reflections_user_id_reflection_date",
        ),
    )
    op.create_index("ix_reflections_user_id", "reflections", ["user_id"])
    op.create_index(
        "ix_reflections_reflection_date", "reflections", ["reflection_date"]
    )


def downgrade() -> None:
    op.drop_index("ix_reflections_reflection_date", table_name="reflections")
    op.drop_index("ix_reflections_user_id", table_name="reflections")
    op.drop_table("reflections")

    op.drop_index(
        "ix_focus_interruptions_session_id", table_name="focus_interruptions"
    )
    op.drop_index(
        "ix_focus_interruptions_user_id", table_name="focus_interruptions"
    )
    op.drop_table("focus_interruptions")

    op.drop_index(
        "uq_focus_sessions_one_open_per_user", table_name="focus_sessions"
    )
    op.drop_index(
        "ix_focus_sessions_user_id_started_at", table_name="focus_sessions"
    )
    op.drop_index("ix_focus_sessions_task_id", table_name="focus_sessions")
    op.drop_index("ix_focus_sessions_user_id", table_name="focus_sessions")
    op.drop_table("focus_sessions")

    bind = op.get_bind()
    focus_interruption_category.drop(bind, checkfirst=True)
    focus_session_status.drop(bind, checkfirst=True)
