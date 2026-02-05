from datetime import datetime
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

    async def bulk_create(self, event_id: int, seat_numbers: list[str]) -> None:
        tickets = [
            Ticket(
                event_id=event_id,
                seat_number=seat,
                status=TicketStatus.AVAILABLE,
            )
            for seat in seat_numbers
        ]
        self.session.add_all(tickets)
        await self.session.flush()

    async def get_by_id(self, ticket_id: int) -> Ticket | None:
        result = await self.session.execute(select(Ticket).where(Ticket.id == ticket_id))
        return result.scalar_one_or_none()

    async def get_by_lock_id(
        self, lock_id: UUID | str, with_lock: bool = False
    ) -> Ticket | None:
        query = select(Ticket).where(Ticket.lock_id == lock_id)
        if with_lock:
            query = query.with_for_update()
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def lock_seat(
        self, ticket_id: int, lock_id: UUID, expires_at: datetime, idempotency_key: str
    ) -> Ticket | None:
        """Lock a seat using FOR UPDATE NOWAIT.

        Returns existing ticket if idempotency_key matches.
        """
        existing_query = select(Ticket).where(
            Ticket.id == ticket_id, Ticket.idempotency_key == idempotency_key
        )
        existing_result = await self.session.execute(existing_query)
        existing_ticket = existing_result.scalar_one_or_none()
        if existing_ticket:
            return existing_ticket

        query = select(Ticket).where(Ticket.id == ticket_id).with_for_update(nowait=True)
        result = await self.session.execute(query)
        ticket = result.scalar_one_or_none()

        if ticket and ticket.status == TicketStatus.AVAILABLE:
            ticket.lock_id = lock_id
            ticket.lock_expires_at = expires_at
            ticket.idempotency_key = idempotency_key
            ticket.status = TicketStatus.RESERVED
            await self.session.flush()
            await self.session.refresh(ticket)
            return ticket

        return None

    async def force_release_by_lock_id(self, lock_id: UUID) -> Ticket | None:
        query = (
            select(Ticket).where(Ticket.lock_id == lock_id).with_for_update(nowait=True)
        )
        result = await self.session.execute(query)
        ticket = result.scalar_one_or_none()

        if ticket is None or ticket.status != TicketStatus.RESERVED:
            return None

        self._clear_lock_fields(ticket)
        await self.session.flush()
        return ticket

    async def release_seat(self, ticket_id: int, lock_id: UUID) -> Ticket | None:
        query = select(Ticket).where(Ticket.id == ticket_id).with_for_update(nowait=True)
        result = await self.session.execute(query)
        ticket = result.scalar_one_or_none()

        if (
            ticket
            and ticket.status == TicketStatus.RESERVED
            and ticket.lock_id == lock_id
        ):
            self._clear_lock_fields(ticket)
            await self.session.flush()
            await self.session.refresh(ticket)
            return ticket

        return None

    @staticmethod
    def _clear_lock_fields(ticket: Ticket) -> None:
        ticket.status = TicketStatus.AVAILABLE
        ticket.lock_id = None
        ticket.lock_expires_at = None
        ticket.idempotency_key = None
