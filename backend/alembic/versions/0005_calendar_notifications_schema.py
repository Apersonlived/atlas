"""Milestone 5 calendar and notification schema.

Revision ID: 0005_calendar_notifications
Revises: 0004_focus_reflection_schema
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_calendar_notifications"
down_revision: str | None = "0004_focus_reflection_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

notification_channel = postgresql.ENUM(
    "ntfy",
    "telegram",
    name="notification_channel",
    create_type=False,
)
notification_event_type = postgresql.ENUM(
    "missing_plan",
    "mit_not_started",
    "due_today",
    "close_out",
    "task_reminder",
    "test",
    name="notification_event_type",
    create_type=False,
)
notification_status = postgresql.ENUM(
    "pending",
    "sent",
    "failed",
    "skipped",
    name="notification_status",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    notification_channel.create(bind, checkfirst=True)
    notification_event_type.create(bind, checkfirst=True)
    notification_status.create(bind, checkfirst=True)

    op.add_column(
        "commitment_settings",
        sa.Column(
            "timezone",
            sa.String(length=64),
            server_default=sa.text("'UTC'"),
            nullable=False,
        ),
    )
    op.add_column(
        "commitment_settings",
        sa.Column(
            "week_start",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "week_start_range",
        "commitment_settings",
        "week_start >= 0 AND week_start <= 6",
    )
    op.create_check_constraint(
        "timezone_not_empty",
        "commitment_settings",
        "length(trim(timezone)) > 0",
    )

    op.add_column(
        "tasks",
        sa.Column(
            "reminder_enabled",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.add_column(
        "tasks",
        sa.Column("reminder_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_check_constraint(
        "reminder_consistent",
        "tasks",
        "NOT reminder_enabled OR reminder_at IS NOT NULL",
    )
    op.create_index(
        "ix_tasks_user_id_reminder_at", "tasks", ["user_id", "reminder_at"]
    )

    op.create_table(
        "calendar_feeds",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_nonce", sa.String(length=128), nullable=True),
        sa.Column(
            "token_created_at", sa.DateTime(timezone=True), nullable=True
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
            name="fk_calendar_feeds_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_calendar_feeds"),
        sa.UniqueConstraint("user_id", name="uq_calendar_feeds_user_id"),
        sa.UniqueConstraint(
            "token_nonce", name="uq_calendar_feeds_token_nonce"
        ),
    )

    op.create_table(
        "calendar_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("event_uid", sa.String(length=255), nullable=False),
        sa.Column(
            "sequence",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("last_modified", sa.DateTime(timezone=True), nullable=False),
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
            name="fk_calendar_events_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_calendar_events"),
        sa.UniqueConstraint(
            "user_id", "event_uid", name="uq_calendar_events_user_event_uid"
        ),
    )
    op.create_index(
        "ix_calendar_events_user_id", "calendar_events", ["user_id"]
    )

    op.create_table(
        "notification_settings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column(
            "enabled",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "channel",
            notification_channel,
            server_default=sa.text("'ntfy'"),
            nullable=False,
        ),
        sa.Column("destination", sa.String(length=255), nullable=True),
        sa.Column(
            "quiet_hours_enabled",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "quiet_start",
            sa.Time(),
            server_default=sa.text("'22:00:00'"),
            nullable=False,
        ),
        sa.Column(
            "quiet_end",
            sa.Time(),
            server_default=sa.text("'07:00:00'"),
            nullable=False,
        ),
        sa.Column(
            "daily_cap",
            sa.Integer(),
            server_default=sa.text("5"),
            nullable=False,
        ),
        sa.Column(
            "missing_plan_time",
            sa.Time(),
            server_default=sa.text("'09:00:00'"),
            nullable=False,
        ),
        sa.Column(
            "mit_not_started_time",
            sa.Time(),
            server_default=sa.text("'11:00:00'"),
            nullable=False,
        ),
        sa.Column(
            "due_today_time",
            sa.Time(),
            server_default=sa.text("'09:00:00'"),
            nullable=False,
        ),
        sa.Column(
            "close_out_time",
            sa.Time(),
            server_default=sa.text("'19:00:00'"),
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
            "daily_cap >= 1 AND daily_cap <= 50",
            name="daily_cap_range",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_notification_settings_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_notification_settings"),
        sa.UniqueConstraint(
            "user_id", name="uq_notification_settings_user_id"
        ),
    )

    op.create_table(
        "notification_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("event_type", notification_event_type, nullable=False),
        sa.Column("event_key", sa.String(length=100), nullable=False),
        sa.Column("event_date", sa.Date(), nullable=False),
        sa.Column(
            "status",
            notification_status,
            server_default=sa.text("'pending'"),
            nullable=False,
        ),
        sa.Column("detail", sa.Text(), nullable=True),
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
            name="fk_notification_logs_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_notification_logs"),
        sa.UniqueConstraint(
            "user_id",
            "event_key",
            "event_date",
            name="uq_notification_logs_user_event_date",
        ),
    )
    op.create_index(
        "ix_notification_logs_user_id_event_date",
        "notification_logs",
        ["user_id", "event_date"],
    )
    op.create_index(
        "ix_notification_logs_user_id_created_at",
        "notification_logs",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_notification_logs_user_id_created_at",
        table_name="notification_logs",
    )
    op.drop_index(
        "ix_notification_logs_user_id_event_date",
        table_name="notification_logs",
    )
    op.drop_table("notification_logs")
    op.drop_table("notification_settings")

    op.drop_index(
        "ix_calendar_events_user_id", table_name="calendar_events"
    )
    op.drop_table("calendar_events")
    op.drop_table("calendar_feeds")

    op.drop_index("ix_tasks_user_id_reminder_at", table_name="tasks")
    op.drop_constraint(
        "reminder_consistent", "tasks", type_="check"
    )
    op.drop_column("tasks", "reminder_at")
    op.drop_column("tasks", "reminder_enabled")

    op.drop_constraint(
        "timezone_not_empty",
        "commitment_settings",
        type_="check",
    )
    op.drop_constraint(
        "week_start_range",
        "commitment_settings",
        type_="check",
    )
    op.drop_column("commitment_settings", "week_start")
    op.drop_column("commitment_settings", "timezone")

    bind = op.get_bind()
    notification_status.drop(bind, checkfirst=True)
    notification_event_type.drop(bind, checkfirst=True)
    notification_channel.drop(bind, checkfirst=True)
