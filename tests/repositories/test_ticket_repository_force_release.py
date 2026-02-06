from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.ticket import Ticket, TicketStatus
from app.repositories.ticket_repository import TicketRepository


@pytest.mark.asyncio
async def test_force_release_reserved_ticket(
    db_session: AsyncSession, default_event: Event
):
    lock_id = uuid4()
    ticket = Ticket(
        event_id=default_event.id,
        seat_number="A1",
        status=TicketStatus.RESERVED,
        lock_id=lock_id,
        lock_expires_at=datetime.now(UTC) + timedelta(minutes=5),
        idempotency_key="test-key",
    )
    db_session.add(ticket)
    await db_session.flush()

    repo = TicketRepository(db_session)
    result = await repo.force_release_by_lock_id(lock_id)

    assert result is not None
    assert result.status == TicketStatus.AVAILABLE
    assert result.lock_id is None
    assert result.lock_expires_at is None
    assert result.idempotency_key is None


@pytest.mark.asyncio
async def test_force_release_nonexistent_lock_id(db_session: AsyncSession):
    repo = TicketRepository(db_session)
    result = await repo.force_release_by_lock_id(uuid4())

    assert result is None


@pytest.mark.asyncio
async def test_force_release_sold_ticket(db_session: AsyncSession, default_event: Event):
    lock_id = uuid4()
    ticket = Ticket(
        event_id=default_event.id,
        seat_number="B1",
        status=TicketStatus.SOLD,
        lock_id=lock_id,
    )
    db_session.add(ticket)
    await db_session.flush()

    repo = TicketRepository(db_session)
    result = await repo.force_release_by_lock_id(lock_id)

    assert result is None


@pytest.mark.asyncio
async def test_force_release_available_ticket(
    db_session: AsyncSession, default_event: Event
):
    ticket = Ticket(
        event_id=default_event.id,
        seat_number="C1",
        status=TicketStatus.AVAILABLE,
    )
    db_session.add(ticket)
    await db_session.flush()

    repo = TicketRepository(db_session)
    result = await repo.force_release_by_lock_id(uuid4())

    assert result is None
