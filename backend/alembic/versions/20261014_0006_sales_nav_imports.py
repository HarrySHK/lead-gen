"""Sales Navigator CSV import batches

Revision ID: 20261014_0006
Revises: 20261002_0005
Create Date: 2026-10-14

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261014_0006"
down_revision: str | None = "20261002_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "lead_import_batches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("filename", sa.String(length=512), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="queued"),
        sa.Column("stats", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "business_leads",
        sa.Column("lead_source", sa.String(length=32), nullable=False, server_default="maps"),
    )
    op.add_column(
        "business_leads",
        sa.Column("import_batch_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_business_leads_import_batch",
        "business_leads",
        "lead_import_batches",
        ["import_batch_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_business_leads_import_batch_id",
        "business_leads",
        ["import_batch_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_business_leads_import_batch_id", table_name="business_leads")
    op.drop_constraint("fk_business_leads_import_batch", "business_leads", type_="foreignkey")
    op.drop_column("business_leads", "import_batch_id")
    op.drop_column("business_leads", "lead_source")
    op.drop_table("lead_import_batches")
