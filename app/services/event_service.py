from app.core.exceptions import EventNotFoundError
from app.repositories.event_repository import EventRepository
from app.repositories.ticket_repository import TicketRepository
from app.schemas.event_schema import (
    EventCreateRequest,
    EventDetailResponse,
    EventListResponse,
    EventResponse,
    SeatStatusCount,
)


class EventService:
    def __init__(self, event_repo: EventRepository, ticket_repo: TicketRepository):
        self.event_repo = event_repo
        self.ticket_repo = ticket_repo

    async def create_event(self, data: EventCreateRequest) -> EventResponse:
        event = await self.event_repo.create(
            name=data.name, date=data.date, venue=data.venue
        )

        await self.ticket_repo.bulk_create(event_id=event.id, seat_numbers=data.seats)

        return EventResponse(
            id=event.id,
            name=event.name,
            date=event.date,
            venue=event.venue,
            total_seats=len(data.seats),
            created_at=event.created_at,
        )

    async def get_event(self, event_id: int) -> EventDetailResponse:
        event = await self.event_repo.get_by_id(event_id)
        if not event:
            raise EventNotFoundError(event_id)

        seat_counts = await self.event_repo.get_seat_counts_by_status(event_id)
        total = sum(seat_counts.values())

        return EventDetailResponse(
            id=event.id,
            name=event.name,
            date=event.date,
            venue=event.venue,
            total_seats=total,
            seat_counts=SeatStatusCount(
                available=seat_counts.get("AVAILABLE", 0),
                reserved=seat_counts.get("RESERVED", 0),
                sold=seat_counts.get("SOLD", 0),
            ),
            created_at=event.created_at,
        )

    async def list_events(self, skip: int = 0, limit: int = 20) -> EventListResponse:
        events = await self.event_repo.get_all_with_ticket_counts(skip=skip, limit=limit)
        total = await self.event_repo.count()

        items = [
            EventResponse(
                id=e.id,
                name=e.name,
                date=e.date,
                venue=e.venue,
                total_seats=e.ticket_count,
                created_at=e.created_at,
            )
            for e in events
        ]

        return EventListResponse(items=items, total=total, skip=skip, limit=limit)
