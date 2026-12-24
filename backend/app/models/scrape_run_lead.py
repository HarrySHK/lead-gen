import uuid

from sqlalchemy import Boolean, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ScrapeRunLead(Base):
    __tablename__ = "scrape_run_leads"
    __table_args__ = (Index("ix_scrape_run_leads_run_id", "run_id"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("scrape_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    lead_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("business_leads.id", ondelete="CASCADE"),
        nullable=False,
    )
    is_new: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
