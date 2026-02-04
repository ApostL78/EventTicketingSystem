import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.models.ticket import TicketStatus
from app.repositories.ticket_repository import TicketRepository


@pytest.mark.asyncio
async def test_prevent_overwrite_reservation(db_session, default_event):
    repo = TicketRepository(db_session)

    # 1. Create a ticket
    ticket = await repo.create(event_id=default_event.id, seat_number="X1")

    # 2. Legitimate user reserves it
    lock_id_1 = uuid.uuid4()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    idempotency_key = "idemp-key-1"
    await repo.lock_seat(ticket.id, lock_id_1, expires_at, idempotency_key)

    # Verify it is RESERVED
    t1 = await repo.get_by_id(ticket.id)
    assert t1.status == TicketStatus.RESERVED
    assert t1.lock_id == lock_id_1

    # 3. Attacker tries to reserve the SAME ticket
    lock_id_attacker = uuid.uuid4()
    expires_at_2 = datetime.now(timezone.utc) + timedelta(minutes=15)
    idempotency_key_2 = "idemp-key-attacker"
    hijacked_ticket = await repo.lock_seat(
        ticket.id, lock_id_attacker, expires_at_2, idempotency_key_2
    )

    # Assertions for SECURITY FIX:
    # 1. hijacked_ticket should be None (failed to lock)
    assert (
        hijacked_ticket is None
    ), "Security Breach: Attacker was able to lock a reserved seat!"

    # 2. The ticket should still hold the original lock
    t2 = await repo.get_by_id(ticket.id)
    assert t2.lock_id == lock_id_1
    assert t2.status == TicketStatus.RESERVED
