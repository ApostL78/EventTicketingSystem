from unittest.mock import ANY, AsyncMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.ticket import Ticket, TicketStatus


try:
    from app.services.ticket_service import TicketService
except ImportError:
    pass


@pytest.mark.asyncio
async def test_reserve_seat_success():
    mock_repo = AsyncMock()
    # Ticket.id represents the ticket_id from request
    mock_ticket = Ticket(id=100, status=TicketStatus.RESERVED, lock_id=uuid4())

    async def lock_seat_side_effect(ticket_id, lock_id, expires_at, idempotency_key):
        mock_ticket.lock_id = lock_id
        return mock_ticket

    mock_repo.lock_seat.side_effect = lock_seat_side_effect

    # Mock DB not needed in call if repo has it
    service = TicketService(mock_repo)

    with patch(
        "app.services.ticket_service.publish_delayed_message", new_callable=AsyncMock
    ) as mock_publish:
        result = await service.reserve_seat(ticket_id=100, idempotency_key="key-123")

        assert result == mock_ticket
        # lock_seat called with ticket_id and a generated UUID
        mock_repo.lock_seat.assert_called_once_with(
            ticket_id=100, lock_id=ANY, expires_at=ANY, idempotency_key="key-123"
        )

        mock_publish.assert_called_once()


@pytest.mark.asyncio
async def test_reserve_seat_idempotent_return():
    mock_repo = AsyncMock()
    existing_lock_id = uuid4()
    mock_ticket = Ticket(id=100, status=TicketStatus.RESERVED, lock_id=existing_lock_id)
    mock_repo.lock_seat.return_value = mock_ticket

    service = TicketService(mock_repo)

    with patch(
        "app.services.ticket_service.publish_delayed_message", new_callable=AsyncMock
    ) as mock_publish:
        # The service will generate a NEW lock_id, but the repo returns existing ticket
        result = await service.reserve_seat(ticket_id=100, idempotency_key="key-123")

        assert result == mock_ticket
        # messaging should NOT be called for idempotent return
        mock_publish.assert_not_called()


@pytest.mark.asyncio
async def test_reserve_seat_conflict():
    mock_repo = AsyncMock()
    mock_repo.lock_seat.return_value = None  # Simulating locked/missing

    service = TicketService(mock_repo)

    with pytest.raises(HTTPException) as exc:
        await service.reserve_seat(ticket_id=100, idempotency_key="key-123")

    assert exc.value.status_code == 409
