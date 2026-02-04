from uuid import uuid4

import pytest

from app.core.database import get_db
from app.main import app
from app.models.ticket import Ticket, TicketStatus


@pytest.fixture
def override_db(db_session):
    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_confirm_endpoint_success(
    async_client, db_session, override_db, default_event
):
    # Setup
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

    payload = {"lock_id": str(lock_id), "payment_token": "pay_valid"}
    response = await async_client.post("/api/v1/tickets/confirm", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == ticket.id
    assert data["status"] == "SOLD"

    # Verify DB
    await db_session.refresh(ticket)
    assert ticket.status == TicketStatus.SOLD


@pytest.mark.asyncio
async def test_confirm_endpoint_not_found(async_client, override_db):
    payload = {"lock_id": str(uuid4()), "payment_token": "pay_valid"}
    response = await async_client.post("/api/v1/tickets/confirm", json=payload)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_confirm_endpoint_invalid_payment(async_client, override_db):
    payload = {"lock_id": str(uuid4()), "payment_token": ""}
    response = await async_client.post("/api/v1/tickets/confirm", json=payload)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_confirm_endpoint_invalid_uuid(async_client, override_db):
    payload = {"lock_id": "bad-uuid", "payment_token": "pay_valid"}
    response = await async_client.post("/api/v1/tickets/confirm", json=payload)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_confirm_endpoint_missing_fields(async_client, override_db):
    # Missing payment_token
    payload = {"lock_id": str(uuid4())}
    response = await async_client.post("/api/v1/tickets/confirm", json=payload)
    assert response.status_code == 422
