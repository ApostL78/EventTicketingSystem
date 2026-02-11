from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.api.deps import get_ticket_service
from app.main import app


PUBLIC_ENDPOINTS = [
    ("POST", "/api/v1/tickets/reserve", {"event_id": 1, "seat_number": "A1"}),
    (
        "POST",
        "/api/v1/tickets/confirm",
        {"lock_id": "00000000-0000-0000-0000-000000000001"},
    ),
    (
        "POST",
        "/api/v1/tickets/cancel",
        {"lock_id": "00000000-0000-0000-0000-000000000001"},
    ),
]


@pytest.mark.asyncio
@pytest.mark.parametrize("method,url,body", PUBLIC_ENDPOINTS)
async def test_public_endpoint_works_without_token(
    async_client: AsyncClient, method: str, url: str, body
):
    """Public /tickets/* endpoints must NOT require authentication.

    Mock the service to avoid DB calls — we only verify auth is NOT enforced.
    """
    mock_response = {
        "id": 1,
        "ticket_id": 1,
        "status": "AVAILABLE",
        "lock_expires_at": None,
    }
    mock_service = AsyncMock()
    mock_service.reserve_seat.return_value = mock_response
    mock_service.confirm_booking.return_value = mock_response
    mock_service.cancel_reservation.return_value = mock_response
    app.dependency_overrides[get_ticket_service] = lambda: mock_service

    try:
        response = await async_client.request(method, url, json=body)
        assert response.status_code not in (401, 403)
    finally:
        app.dependency_overrides = {}
