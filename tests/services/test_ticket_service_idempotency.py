from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.ticket import Ticket, TicketStatus
from app.services.ticket_service import TicketService


@pytest.mark.asyncio
async def test_confirm_booking_idempotent_success():
    """
    Test that confirming a booking that is already SOLD with the SAME lock_id
    returns success (idempotent behavior) instead of 409 Conflict.
    """
    mock_repo = AsyncMock()
    lock_id = uuid4()

    # Setup ticket that is already SOLD with matching lock_id
    mock_ticket = Ticket(
        id=101, event_id=1, seat_number="A1", status=TicketStatus.SOLD, lock_id=lock_id
    )

    mock_repo.get_by_lock_id.return_value = mock_ticket

    service = TicketService(mock_repo)

    # This should succeed idempotently, not raise 409
    result = await service.confirm_booking(
        lock_id=str(lock_id), payment_token="valid_token"
    )

    assert result.status == TicketStatus.SOLD
    assert result.id == 101


@pytest.mark.asyncio
async def test_cancel_reservation_idempotent_not_found():
    """
    Test that cancelling a reservation that is already AVAILABLE (cancelled)
    where lock_id is cleared results in 404 (Not Found).
    This is the expected idempotent behavior when lock_id is not persisted.
    """
    mock_repo = AsyncMock()
    lock_id = uuid4()

    # Simulate not found (lock cleared)
    mock_repo.get_by_lock_id.return_value = None

    service = TicketService(mock_repo)

    with pytest.raises(HTTPException) as exc:
        await service.cancel_reservation(lock_id=str(lock_id))

    assert exc.value.status_code == 404
