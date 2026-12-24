import uuid

from pydantic import BaseModel, Field


class LeadFilterParams(BaseModel):
    search: str | None = None
    category: str | None = None
    country: str | None = None
    state: str | None = None
    city: str | None = None
    has_email: bool | None = None
    has_website: bool | None = None
    min_rating: float | None = Field(default=None, ge=0, le=5)
    run_id: uuid.UUID | None = None
    enrichment_status: str | None = None
    has_owner_phone: bool | None = None
    has_owner_name: bool | None = None
    import_batch_id: uuid.UUID | None = None
    lead_source: str | None = None
