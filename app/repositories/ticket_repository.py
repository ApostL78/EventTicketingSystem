from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ticket import Ticket, TicketStatus


class TicketRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, event_id: int, seat_number: str) -> Ticket:
        ticket = Ticket(
            event_id=event_id,
            seat_number=seat_number,
            status=TicketStatus.AVAILABLE,
        )
        self.session.add(ticket)
        await self.session.flush()
        await self.session.refresh(ticket)
        return ticket

    async def get_by_id(self, ticket_id: int) -> Ticket | None:
        result = await self.session.execute(select(Ticket).where(Ticket.id == ticket_id))
        return result.scalar_one_or_none()

    async def lock_seat(self, ticket_id: int, lock_id: UUID) -> Ticket | None:
        """
        Locks a seat for booking.
        Uses SELECT ... FOR UPDATE NOWAIT to ensure exclusive access.
        Only locks if status is AVAILABLE.
        """
        query = select(Ticket).where(Ticket.id == ticket_id).with_for_update(nowait=True)
        result = await self.session.execute(query)
        ticket = result.scalar_one_or_none()

        if ticket and ticket.status == TicketStatus.AVAILABLE:
            ticket.lock_id = lock_id
            ticket.status = TicketStatus.RESERVED
            self.session.add(ticket)
            await self.session.flush()
            await self.session.refresh(ticket)
            return ticket

        return None
