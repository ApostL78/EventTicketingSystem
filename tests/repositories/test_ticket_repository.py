import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import DBAPIError, OperationalError

from app.models.event import Event
from app.models.ticket import TicketStatus
from app.repositories.ticket_repository import TicketRepository


@pytest.mark.asyncio
async def test_create_and_get_ticket(db_session, default_event):
    repo = TicketRepository(db_session)

    # Create
    ticket = await repo.create(event_id=default_event.id, seat_number="A1")
    assert ticket.id is not None
    assert ticket.seat_number == "A1"
    assert ticket.status == TicketStatus.AVAILABLE

    # Get
    fetched = await repo.get_by_id(ticket.id)
    assert fetched is not None
    assert fetched.id == ticket.id
    assert fetched.seat_number == "A1"


@pytest.mark.asyncio
async def test_lock_seat_success(db_session, default_event):
    repo = TicketRepository(db_session)
    ticket = await repo.create(event_id=default_event.id, seat_number="B1")

    lock_id = uuid.uuid4()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    idempotency_key = f"idemp-{uuid.uuid4()}"

    locked_ticket = await repo.lock_seat(ticket.id, lock_id, expires_at, idempotency_key)

    assert locked_ticket is not None
    assert locked_ticket.lock_id == lock_id
    assert locked_ticket.status == TicketStatus.RESERVED


@pytest.mark.asyncio
async def test_lock_seat_concurrency(session_factory):
    # Setup: Create an event and ticket first using a separate session
    ticket_id = None
    async with session_factory() as session:
        event = Event(
            name="Test", date=datetime(2026, 1, 1, tzinfo=timezone.utc), venue="V"
        )
        session.add(event)
        await session.flush()
        repo = TicketRepository(session)
        ticket = await repo.create(event_id=event.id, seat_number="C1")
        ticket_id = ticket.id
        await session.commit()

    lock_id_1 = uuid.uuid4()
    lock_id_2 = uuid.uuid4()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    idemp_key_1 = "key-1"
    idemp_key_2 = "key-2"

    async def acquire_lock_1():
        async with session_factory() as session:
            repo = TicketRepository(session)
            await repo.lock_seat(ticket_id, lock_id_1, expires_at, idemp_key_1)
            # Hold lock for 1 second
            await asyncio.sleep(1.0)
            await session.commit()

    async def acquire_lock_2():
        # Wait for T1 to grab lock
        await asyncio.sleep(0.2)
        async with session_factory() as session:
            repo = TicketRepository(session)
            try:
                await repo.lock_seat(ticket_id, lock_id_2, expires_at, idemp_key_2)
                return None
            except (OperationalError, DBAPIError) as e:
                # We expect a DB error due to locking
                return e
            except Exception as e:
                return e

    # Run both tasks concurrently
    results = await asyncio.gather(acquire_lock_1(), acquire_lock_2())
    exception_raised = results[1]

    # We expect an exception from Task 2
    assert exception_raised is not None
    # Verify it's related to locking
    assert isinstance(exception_raised, (OperationalError, DBAPIError))


@pytest.mark.asyncio
async def test_get_by_lock_id(db_session, default_event):
    repo = TicketRepository(db_session)
    ticket = await repo.create(event_id=default_event.id, seat_number="D1")

    # Lock the ticket
    lock_id = uuid.uuid4()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    await repo.lock_seat(ticket.id, lock_id, expires_at, "idemp-test")

    # Fetch by lock_id
    fetched = await repo.get_by_lock_id(lock_id)
    assert fetched is not None
    assert fetched.id == ticket.id
    assert fetched.lock_id == lock_id

    # Fetch by invalid lock_id
    invalid = await repo.get_by_lock_id(uuid.uuid4())
    assert invalid is None
