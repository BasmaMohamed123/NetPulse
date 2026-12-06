from datetime import datetime
from pydantic import BaseModel, ConfigDict


class IncidentCreate(BaseModel):
    device_id: int
    severity: str
    status: str = "Open"


class IncidentUpdate(BaseModel):
    severity: str | None = None
    status: str | None = None


class IncidentResponse(BaseModel):
    id: int
    device_id: int
    severity: str
    status: str
    started_at: datetime
    resolved_at: datetime | None

    model_config = ConfigDict(from_attributes=True)