"""Milestone 3 Idea Inbox schema: ideas.

Revision ID: 0003_ideas_inbox
Revises: 0002_planning_schema
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_ideas_inbox"
down_revision: str | None = "0002_planning_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

idea_status = postgresql.ENUM(
    "parked",
    "promoted",
    "discarded",
    name="idea_status",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    idea_status.create(bind, checkfirst=True)

    op.create_table(
        "ideas",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "status",
            idea_status,
            server_default=sa.text("'parked'"),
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
            "length(trim(title)) > 0", name="ck_ideas_title_not_empty"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_ideas_user_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_ideas_project_id_projects",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ideas"),
    )
    op.create_index("ix_ideas_user_id", "ideas", ["user_id"])
    op.create_index("ix_ideas_project_id", "ideas", ["project_id"])
    op.create_index("ix_ideas_user_id_status", "ideas", ["user_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_ideas_user_id_status", table_name="ideas")
    op.drop_index("ix_ideas_project_id", table_name="ideas")
    op.drop_index("ix_ideas_user_id", table_name="ideas")
    op.drop_table("ideas")

    bind = op.get_bind()
    idea_status.drop(bind, checkfirst=True)
