from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class TicketReserveRequest(BaseModel):
    ticket_id: int


class TicketResponse(BaseModel):
    id: int
    ticket_id: int
    status: str
    lock_expires_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
