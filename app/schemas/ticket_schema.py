from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TicketReserveRequest(BaseModel):
    ticket_id: int = Field(
        ..., description="Unique identifier of the ticket to reserve", examples=[123]
    )


class TicketCancelRequest(BaseModel):
    lock_id: str = Field(
        ...,
        description="The lock ID of the reservation to cancel",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )


class TicketResponse(BaseModel):
    id: int = Field(
        ..., description="Internal database ID of the reservation", examples=[1]
    )
    ticket_id: int = Field(..., description="ID of the reserved ticket", examples=[101])
    status: str = Field(
        ...,
        description="Current status of the reservation (e.g., RESERVED, SOLD)",
        examples=["RESERVED"],
    )
    lock_id: UUID | None = Field(
        None,
        description="Lock ID needed to confirm or cancel the reservation",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    lock_expires_at: datetime | None = Field(
        None,
        description="Timestamp when the reservation lock expires",
        examples=["2026-01-18T12:30:00Z"],
    )

    model_config = ConfigDict(from_attributes=True)


class BookingConfirmation(BaseModel):
    lock_id: str = Field(..., description="The lock ID received during reservation")
    payment_token: str = Field(..., description="Payment token (mock)")


class BookingResponse(BaseModel):
    id: int = Field(..., description="Ticket ID")
    status: str = Field(..., description="Ticket status")
    seat_number: str = Field(..., description="Seat number")

    model_config = ConfigDict(from_attributes=True)


class AdminLockReleaseRequest(BaseModel):
    lock_id: str = Field(
        ...,
        description="UUID of the lock to force-release",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )

    @field_validator("lock_id")
    @classmethod
    def validate_lock_id_uuid(cls, v: str) -> str:
        try:
            UUID(v)
        except (ValueError, AttributeError) as e:
            raise ValueError("lock_id must be a valid UUID") from e
        return v


class AdminLockReleaseResponse(BaseModel):
    ticket_id: int
    seat_number: str
    event_id: int
    previous_status: str = "RESERVED"
    current_status: str = "AVAILABLE"


class ErrorResponse(BaseModel):
    detail: str = Field(
        ...,
        description="Detailed error message",
        examples=["Ticket 123 is already reserved"],
    )
    error_code: str = Field(
        ...,
        description="Machine-readable error code",
        examples=["TICKET_ALREADY_RESERVED"],
    )
