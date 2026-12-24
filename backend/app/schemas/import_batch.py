import uuid
from datetime import datetime

from pydantic import BaseModel


class ImportBatchResponse(BaseModel):
    id: uuid.UUID
    filename: str
    status: str
    stats: dict
    error_message: str | None
    created_at: datetime
    finished_at: datetime | None

    model_config = {"from_attributes": True}


class ImportBatchCreateResponse(BaseModel):
    batch: ImportBatchResponse
    message: str
