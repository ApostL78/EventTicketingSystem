from uuid import uuid4

import pytest
from httpx import AsyncClient

from app.core.database import get_db
from app.main import app
from app.models.ticket import Ticket, TicketStatus


@pytest.mark.asyncio
async def test_cancel_reservation_endpoint_integration(
    async_client: AsyncClient, db_session, default_event
):
    # Override dependency to use the test database session
    app.dependency_overrides[get_db] = lambda: db_session

    try:
        # 1. Seed the database with a RESERVED ticket
        lock_id = uuid4()
        ticket = Ticket(
            event_id=default_event.id,
            seat_number="A1",
            status=TicketStatus.RESERVED,
            lock_id=lock_id,
        )
        db_session.add(ticket)
        await db_session.commit()
        await db_session.refresh(ticket)

        # 2. Call the cancel endpoint
        response = await async_client.post(
            "/api/v1/tickets/cancel", json={"lock_id": str(lock_id)}
        )

        # 3. Verify Response
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "AVAILABLE"
        assert data["ticket_id"] == ticket.id

        # 4. Verify Database State
        await db_session.refresh(ticket)
        assert ticket.status == TicketStatus.AVAILABLE
        assert ticket.lock_id is None
        assert ticket.lock_expires_at is None
        assert ticket.idempotency_key is None

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_cancel_reservation_endpoint_not_found(
    async_client: AsyncClient, db_session
):
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        # Call with random lock_id
        response = await async_client.post(
            "/api/v1/tickets/cancel", json={"lock_id": str(uuid4())}
        )
        assert response.status_code == 404
    finally:
        app.dependency_overrides = {}
