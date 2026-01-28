from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EventCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Event name")
    date: datetime = Field(..., description="Event date and time (ISO 8601, UTC)")
    venue: str = Field(..., min_length=1, max_length=255, description="Venue name")
    seats: list[str] = Field(..., min_length=1, description="List of seat identifiers")

    @field_validator("seats")
    @classmethod
    def validate_seats(cls, v: list[str]) -> list[str]:
        for seat in v:
            if not seat.strip():
                raise ValueError("Seat identifiers must not be empty")
        if len(v) != len(set(v)):
            raise ValueError("Duplicate seat numbers are not allowed")
        return v


class EventResponse(BaseModel):
    id: int = Field(..., description="Event ID")
    name: str = Field(..., description="Event name")
    date: datetime = Field(..., description="Event date and time")
    venue: str = Field(..., description="Venue name")
    total_seats: int = Field(..., description="Total number of seats")
    created_at: datetime = Field(..., description="Creation timestamp")

    model_config = ConfigDict(from_attributes=True)


class SeatStatusCount(BaseModel):
    available: int = Field(0, description="Number of available seats")
    reserved: int = Field(0, description="Number of reserved seats")
    sold: int = Field(0, description="Number of sold seats")


class EventDetailResponse(BaseModel):
    id: int = Field(..., description="Event ID")
    name: str = Field(..., description="Event name")
    date: datetime = Field(..., description="Event date and time")
    venue: str = Field(..., description="Venue name")
    total_seats: int = Field(..., description="Total number of seats")
    seat_counts: SeatStatusCount = Field(..., description="Seat counts by status")
    created_at: datetime = Field(..., description="Creation timestamp")

    model_config = ConfigDict(from_attributes=True)


class EventListResponse(BaseModel):
    items: list[EventResponse] = Field(..., description="List of events")
    total: int = Field(..., description="Total number of events")
    skip: int = Field(..., description="Offset")
    limit: int = Field(..., description="Limit")
