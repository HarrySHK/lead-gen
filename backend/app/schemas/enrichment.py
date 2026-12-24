import uuid
from datetime import datetime

from pydantic import BaseModel


class EnrichmentAttemptResponse(BaseModel):
    id: uuid.UUID
    step: str
    success: bool
    detail: str | None
    evidence: dict
    created_at: datetime

    model_config = {"from_attributes": True}


class ReEnrichResponse(BaseModel):
    lead_id: uuid.UUID
    message: str
    task: str
