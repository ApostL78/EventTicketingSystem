from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.models.ticket import Ticket, TicketStatus
from app.repositories.ticket_repository import TicketRepository
from app.services.ticket_service import ReleaseResult, TicketService


@pytest.mark.asyncio
async def test_release_seat_if_reserved_success():
    mock_repo = AsyncMock(spec=TicketRepository)
    lock_id_str = str(uuid4())
    ticket_id = 100

    # Mock released ticket
    mock_ticket = Ticket(id=ticket_id, status=TicketStatus.AVAILABLE, lock_id=None)
    mock_repo.release_seat.return_value = mock_ticket

    service = TicketService(mock_repo)

    result = await service.release_seat_if_reserved(ticket_id, lock_id_str)

    assert result == ReleaseResult.RELEASED
    mock_repo.release_seat.assert_called_once()
    args, _ = mock_repo.release_seat.call_args
    assert args[0] == ticket_id
    assert str(args[1]) == lock_id_str


@pytest.mark.asyncio
async def test_release_seat_if_reserved_wrong_lock():
    mock_repo = AsyncMock(spec=TicketRepository)
    # 1. release_seat returns None (failed to release)
    mock_repo.release_seat.return_value = None

    # 2. get_by_id returns ticket with MISMATCHED lock
    different_lock = uuid4()
    mock_ticket = Ticket(id=100, status=TicketStatus.RESERVED, lock_id=different_lock)
    mock_repo.get_by_id.return_value = mock_ticket

    service = TicketService(mock_repo)

    result = await service.release_seat_if_reserved(100, str(uuid4()))

    assert result == ReleaseResult.LOCK_MISMATCH
    mock_repo.release_seat.assert_called_once()
    mock_repo.get_by_id.assert_called_once()


@pytest.mark.asyncio
async def test_release_seat_if_reserved_not_reserved():
    mock_repo = AsyncMock(spec=TicketRepository)
    mock_repo.release_seat.return_value = None

    mock_ticket = Ticket(id=100, status=TicketStatus.SOLD, lock_id=None)  # Not RESERVED
    mock_repo.get_by_id.return_value = mock_ticket

    service = TicketService(mock_repo)

    result = await service.release_seat_if_reserved(100, str(uuid4()))

    assert result == ReleaseResult.NOT_RESERVED


@pytest.mark.asyncio
async def test_release_seat_if_reserved_not_found():
    mock_repo = AsyncMock(spec=TicketRepository)
    mock_repo.release_seat.return_value = None
    mock_repo.get_by_id.return_value = None

    service = TicketService(mock_repo)

    result = await service.release_seat_if_reserved(100, str(uuid4()))

    assert result == ReleaseResult.NOT_FOUND
