import enum

from sqlalchemy import Column, DateTime, Enum, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.core.database import Base


class TicketStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    RESERVED = "RESERVED"
    SOLD = "SOLD"


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, nullable=False, index=True)
    seat_number = Column(String, nullable=False)
    status = Column(Enum(TicketStatus), default=TicketStatus.AVAILABLE, nullable=False)
    lock_id = Column(UUID(as_uuid=True), nullable=True)
    lock_expires_at = Column(DateTime(timezone=True), nullable=True)
    idempotency_key = Column(String, nullable=True, index=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    @property
    def ticket_id(self):
        return self.id
