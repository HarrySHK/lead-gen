import uuid
from datetime import datetime

from pydantic import BaseModel


class ScrapeRunResponse(BaseModel):
    id: uuid.UUID
    profile_id: uuid.UUID | None
    trigger: str
    status: str
    gosom_job_id: str | None
    stats: dict
    error_message: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ScrapeRunCreateResponse(BaseModel):
    run: ScrapeRunResponse
    message: str
