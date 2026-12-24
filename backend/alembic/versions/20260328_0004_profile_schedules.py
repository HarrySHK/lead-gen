"""profile schedules

Revision ID: 20260328_0004
Revises: 20260328_0003
Create Date: 2026-03-28

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260328_0004"
down_revision: Union[str, None] = "20260328_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "search_profiles",
        sa.Column("schedule_enabled", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "search_profiles",
        sa.Column("schedule_kind", sa.String(length=32), nullable=False, server_default="none"),
    )
    op.add_column(
        "search_profiles",
        sa.Column("schedule_interval_days", sa.Integer(), nullable=True),
    )
    op.add_column(
        "search_profiles",
        sa.Column(
            "schedule_time_utc",
            sa.String(length=5),
            nullable=False,
            server_default="06:00",
        ),
    )
    op.add_column(
        "search_profiles",
        sa.Column("schedule_weekday", sa.Integer(), nullable=True),
    )
    op.add_column(
        "search_profiles",
        sa.Column("next_run_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "search_profiles",
        sa.Column("last_scheduled_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        op.f("ix_search_profiles_next_run_at"),
        "search_profiles",
        ["next_run_at"],
        unique=False,
    )
    op.alter_column("search_profiles", "schedule_enabled", server_default=None)
    op.alter_column("search_profiles", "schedule_kind", server_default=None)
    op.alter_column("search_profiles", "schedule_time_utc", server_default=None)


def downgrade() -> None:
    op.drop_index(op.f("ix_search_profiles_next_run_at"), table_name="search_profiles")
    op.drop_column("search_profiles", "last_scheduled_at")
    op.drop_column("search_profiles", "next_run_at")
    op.drop_column("search_profiles", "schedule_weekday")
    op.drop_column("search_profiles", "schedule_time_utc")
    op.drop_column("search_profiles", "schedule_interval_days")
    op.drop_column("search_profiles", "schedule_kind")
    op.drop_column("search_profiles", "schedule_enabled")
