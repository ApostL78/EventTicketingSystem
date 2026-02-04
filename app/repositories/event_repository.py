from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.ticket import Ticket, TicketStatus


class EventRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, name: str, date: datetime, venue: str) -> Event:
        event = Event(name=name, date=date, venue=venue)
        self.session.add(event)
        await self.session.flush()
        await self.session.refresh(event)
        return event

    async def get_by_id(self, event_id: int) -> Event | None:
        result = await self.session.execute(select(Event).where(Event.id == event_id))
        return result.scalar_one_or_none()

    async def get_all(self, skip: int = 0, limit: int = 20) -> list[Event]:
        result = await self.session.execute(
            select(Event).offset(skip).limit(limit).order_by(Event.id)
        )
        return list(result.scalars().all())

    async def get_all_with_ticket_counts(
        self, skip: int = 0, limit: int = 20
    ) -> list[Event]:
        query = (
            select(Event, func.count(Ticket.id).label("ticket_count"))
            .outerjoin(Ticket, Ticket.event_id == Event.id)
            .group_by(Event.id)
            .order_by(Event.id)
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(query)
        rows = result.all()
        events = []
        for event, ticket_count in rows:
            event.ticket_count = ticket_count
            events.append(event)
        return events

    async def count(self) -> int:
        result = await self.session.execute(select(func.count(Event.id)))
        return result.scalar_one()

    async def get_tickets_for_event(
        self, event_id: int, status: TicketStatus | None = None
    ) -> list[Ticket]:
        query = select(Ticket).where(Ticket.event_id == event_id)
        if status is not None:
            query = query.where(Ticket.status == status)
        query = query.order_by(Ticket.seat_number)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_seat_counts_by_status(self, event_id: int) -> dict[str, int]:
        result = await self.session.execute(
            select(Ticket.status, func.count(Ticket.id))
            .where(Ticket.event_id == event_id)
            .group_by(Ticket.status)
        )
        return {
            status.value if isinstance(status, TicketStatus) else status: count
            for status, count in result.all()
        }
