from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException

from app.models.ticket import Ticket, TicketStatus
from app.services.ticket_service import TicketService


@pytest.fixture
def mock_repo():
    repo = AsyncMock()
    repo.session = AsyncMock()
    return repo


@pytest.fixture
def service(mock_repo):
    return TicketService(mock_repo)


@pytest.mark.asyncio
async def test_cancel_reservation_success(service, mock_repo):
    lock_id = str(uuid4())
    ticket = Ticket(id=1, status=TicketStatus.RESERVED, lock_id=uuid4(), seat_number="A1")
    mock_repo.get_by_lock_id.return_value = ticket

    response = await service.cancel_reservation(lock_id)

    assert ticket.status == TicketStatus.AVAILABLE
    assert ticket.lock_id is None
    assert ticket.lock_expires_at is None
    assert ticket.idempotency_key is None
    mock_repo.session.commit.assert_awaited_once()
    assert response.status == "AVAILABLE"

    # Verify strict locking requirement
    mock_repo.get_by_lock_id.assert_called_once()
    call_args = mock_repo.get_by_lock_id.call_args
    assert call_args[0][0] == UUID(lock_id)
    assert call_args[1]["with_lock"] is True


@pytest.mark.asyncio
async def test_cancel_reservation_not_found(service, mock_repo):
    lock_id = str(uuid4())
    mock_repo.get_by_lock_id.return_value = None

    with pytest.raises(HTTPException) as exc_info:
        await service.cancel_reservation(lock_id)

    assert exc_info.value.status_code == 404
    assert "Reservation not found" in exc_info.value.detail


@pytest.mark.asyncio
async def test_cancel_reservation_not_reserved(service, mock_repo):
    lock_id = str(uuid4())
    ticket = Ticket(id=1, status=TicketStatus.SOLD, lock_id=uuid4(), seat_number="A1")
    mock_repo.get_by_lock_id.return_value = ticket

    with pytest.raises(HTTPException) as exc_info:
        await service.cancel_reservation(lock_id)

    assert exc_info.value.status_code == 409
    assert "Ticket is not in RESERVED state" in exc_info.value.detail


@pytest.mark.asyncio
async def test_reserve_cancel_reserve_flow(service, mock_repo):
    # 1. Setup initial RESERVED state
    ticket_id = 1
    lock_id = str(uuid4())
    ticket = Ticket(
        id=ticket_id,
        status=TicketStatus.RESERVED,
        lock_id=UUID(lock_id),
        seat_number="A1",
    )
    mock_repo.get_by_lock_id.return_value = ticket

    # 2. Cancel Reservation
    await service.cancel_reservation(lock_id)

    # Assert state is cleared
    assert ticket.status == TicketStatus.AVAILABLE
    assert ticket.lock_id is None

    # 3. Re-reserve
    new_lock_id = uuid4()
    mock_repo.lock_seat.return_value = Ticket(
        id=ticket_id, status=TicketStatus.RESERVED, lock_id=new_lock_id, seat_number="A1"
    )

    # Mocking publish_delayed_message implicitly since it's imported in service
    # Ideally we should mock the external call, but let's see if it errors.
    # We need to mock 'app.services.ticket_service.publish_delayed_message'

    with pytest.MonkeyPatch.context() as m:
        m.setattr("app.services.ticket_service.publish_delayed_message", AsyncMock())

        new_ticket = await service.reserve_seat(ticket_id, "new-idempotency-key")

        assert new_ticket.status == TicketStatus.RESERVED
        assert new_ticket.lock_id == new_lock_id
