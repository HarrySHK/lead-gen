"""phase1 scrape links

Revision ID: 20260325_0002
Revises: 20260325_0001
Create Date: 2026-03-25

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260325_0002"
down_revision: Union[str, None] = "20260325_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("scrape_runs", sa.Column("gosom_job_id", sa.String(length=64), nullable=True))
    op.create_index(
        op.f("ix_scrape_runs_gosom_job_id"), "scrape_runs", ["gosom_job_id"], unique=False
    )

    op.create_table(
        "scrape_run_leads",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("lead_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("is_new", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["lead_id"], ["business_leads.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["run_id"], ["scrape_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_scrape_run_leads_run_id", "scrape_run_leads", ["run_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_scrape_run_leads_run_id", table_name="scrape_run_leads")
    op.drop_table("scrape_run_leads")
    op.drop_index(op.f("ix_scrape_runs_gosom_job_id"), table_name="scrape_runs")
    op.drop_column("scrape_runs", "gosom_job_id")
