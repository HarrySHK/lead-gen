import uuid
from datetime import datetime

from pydantic import BaseModel, computed_field


class LeadResponse(BaseModel):
    id: uuid.UUID
    title: str
    category: str | None
    phone: str | None
    website: str | None
    emails: list[str]
    description: str | None
    address: str | None
    city: str | None
    state: str | None
    country: str | None
    rating: float | None
    review_count: int | None
    source_url: str | None
    owner_name: str | None
    owner_title: str | None
    owner_phone: str | None
    owner_phone_source: str | None
    owner_phone_confidence: float | None
    owner_email: str | None = None
    enrichment_status: str
    lead_source: str = "maps"
    import_batch_id: uuid.UUID | None = None
    last_enriched_at: datetime | None
    first_seen_at: datetime
    last_seen_at: datetime

    model_config = {"from_attributes": True}

    @computed_field  # type: ignore[prop-decorator]
    @property
    def business_emails(self) -> list[str]:
        raw = list(self.emails or [])
        if self.owner_email:
            return [email for email in raw if email != self.owner_email]
        return raw


class LeadListResponse(BaseModel):
    items: list[LeadResponse]
    total: int
    page: int
    page_size: int
