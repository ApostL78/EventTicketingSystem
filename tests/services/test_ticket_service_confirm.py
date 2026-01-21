from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.ticket import Ticket, TicketStatus
from app.schemas.ticket_schema import BookingResponse
from app.services.ticket_service import TicketService


@pytest.mark.asyncio
async def test_confirm_booking_success():
    repo = AsyncMock()
    repo.session = AsyncMock()  # Mock session for commit
    service = TicketService(repo)

    lock_id_uuid = uuid4()
    lock_id = str(lock_id_uuid)
    payment_token = "pay_valid"

    # Mock ticket found and reserved
    ticket = Ticket(
        id=1, status=TicketStatus.RESERVED, lock_id=lock_id_uuid, seat_number="A1"
    )
    repo.get_by_lock_id.return_value = ticket

    response = await service.confirm_booking(lock_id, payment_token)

    assert isinstance(response, BookingResponse)
    assert response.status == "SOLD"
    assert response.id == 1
    assert response.seat_number == "A1"
    assert ticket.status == TicketStatus.SOLD

    repo.get_by_lock_id.assert_awaited_once_with(lock_id_uuid, with_lock=True)
    repo.session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_confirm_booking_invalid_payment():
    repo = AsyncMock()
    service = TicketService(repo)

    with pytest.raises(HTTPException) as exc:
        await service.confirm_booking("lock1", "")  # empty token
    assert exc.value.status_code == 400
    assert "payment" in exc.value.detail.lower()


@pytest.mark.asyncio
async def test_confirm_booking_invalid_uuid():
    repo = AsyncMock()
    service = TicketService(repo)

    with pytest.raises(HTTPException) as exc:
        await service.confirm_booking("invalid-uuid", "pay_valid")
    assert exc.value.status_code == 400
    assert "lock_id format" in exc.value.detail


@pytest.mark.asyncio
async def test_confirm_booking_not_found():
    repo = AsyncMock()
    service = TicketService(repo)
    repo.get_by_lock_id.return_value = None

    lock_id = str(uuid4())
    with pytest.raises(HTTPException) as exc:
        await service.confirm_booking(lock_id, "pay_valid")
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_confirm_booking_not_reserved():
    repo = AsyncMock()
    service = TicketService(repo)
    ticket = Ticket(id=1, status=TicketStatus.AVAILABLE)
    repo.get_by_lock_id.return_value = ticket

    lock_id = str(uuid4())
    with pytest.raises(HTTPException) as exc:
        await service.confirm_booking(lock_id, "pay_valid")
    assert exc.value.status_code == 409
