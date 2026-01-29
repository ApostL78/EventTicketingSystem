import enum

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class TicketStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    RESERVED = "RESERVED"
    SOLD = "SOLD"


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (
        UniqueConstraint("event_id", "seat_number", name="uq_ticket_event_seat"),
    )

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False, index=True)
    event = relationship("Event", back_populates="tickets")
    seat_number = Column(String, nullable=False)
    status = Column(Enum(TicketStatus), default=TicketStatus.AVAILABLE, nullable=False)
    lock_id = Column(UUID(as_uuid=True), nullable=True)
    lock_expires_at = Column(DateTime(timezone=True), nullable=True)
    idempotency_key = Column(String, nullable=True, index=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    @property
    def ticket_id(self) -> int:
        return self.id
