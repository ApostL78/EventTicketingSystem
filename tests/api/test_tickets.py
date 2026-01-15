from datetime import datetime
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.main import app


# Expecting import error or 404
try:
    from app.api.deps import get_ticket_service
except ImportError:
    get_ticket_service = None


@pytest.mark.asyncio
async def test_reserve_seat_endpoint_success(async_client: AsyncClient):
    mock_service = AsyncMock()
    mock_ticket = AsyncMock()
    mock_ticket.id = 1
    # TicketResponse schema expects ticket_id
    mock_ticket.ticket_id = 1
    mock_ticket.status = "RESERVED"
    mock_ticket.lock_id = "some-uuid"
    mock_ticket.lock_expires_at = datetime.now()

    # The return value of reserve_seat is expected to be a Ticket object
    # (SQLAlchemy model). The response_model converts it to Pydantic model.
    mock_service.reserve_seat.return_value = mock_ticket

    # Override dependency if it exists
    if get_ticket_service:
        app.dependency_overrides[get_ticket_service] = lambda: mock_service

    try:
        response = await async_client.post(
            "/api/v1/tickets/reserve",
            json={"ticket_id": 1},
            headers={"Idempotency-Key": "unique-key-123"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["ticket_id"] == 1
        assert data["status"] == "RESERVED"

        mock_service.reserve_seat.assert_called_once_with(
            ticket_id=1, idempotency_key="unique-key-123"
        )
    finally:
        # Cleanup
        app.dependency_overrides = {}
