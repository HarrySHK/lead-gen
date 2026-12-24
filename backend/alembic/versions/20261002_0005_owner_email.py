"""Add owner_email to business_leads

Revision ID: 20261002_0005
Revises: 20260328_0004
Create Date: 2026-10-02

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261002_0005"
down_revision: str | None = "20260328_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "business_leads",
        sa.Column("owner_email", sa.String(length=320), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("business_leads", "owner_email")
