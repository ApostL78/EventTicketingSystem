import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.models.ticket import TicketStatus
from app.repositories.ticket_repository import TicketRepository


@pytest.mark.asyncio
async def test_release_seat(db_session, default_event):
    repo = TicketRepository(db_session)
    ticket = await repo.create(event_id=default_event.id, seat_number="A1")

    lock_id = uuid.uuid4()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    idempotency_key = "test-key"

    # Lock the seat first
    locked_ticket = await repo.lock_seat(ticket.id, lock_id, expires_at, idempotency_key)
    assert locked_ticket.status == TicketStatus.RESERVED

    # Release the seat
    released_ticket = await repo.release_seat(ticket.id, lock_id)

    assert released_ticket is not None
    assert released_ticket.status == TicketStatus.AVAILABLE
    assert released_ticket.lock_id is None
    assert released_ticket.lock_expires_at is None
    assert released_ticket.idempotency_key is None


@pytest.mark.asyncio
async def test_release_seat_wrong_lock(db_session, default_event):
    repo = TicketRepository(db_session)
    ticket = await repo.create(event_id=default_event.id, seat_number="A2")

    lock_id = uuid.uuid4()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    idempotency_key = "test-key-2"

    await repo.lock_seat(ticket.id, lock_id, expires_at, idempotency_key)

    # Try to release with wrong lock_id
    wrong_lock_id = uuid.uuid4()
    result = await repo.release_seat(ticket.id, wrong_lock_id)

    assert result is None

    # Verify still reserved
    refreshed = await repo.get_by_id(ticket.id)
    assert refreshed.status == TicketStatus.RESERVED
