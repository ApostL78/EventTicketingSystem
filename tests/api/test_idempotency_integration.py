import asyncio
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from httpx import AsyncClient

from app.core.database import get_db
from app.main import app
from app.models.event import Event
from app.models.ticket import Ticket, TicketStatus


@pytest.mark.asyncio
async def test_confirm_booking_idempotency_integration(
    async_client: AsyncClient, db_session, default_event
):
    # Override get_db to use test session
    app.dependency_overrides[get_db] = lambda: db_session

    try:
        # 1. Create a RESERVED ticket in DB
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

        # 2. Call Confirm (1st time)
        response1 = await async_client.post(
            "/api/v1/tickets/confirm",
            json={"lock_id": str(lock_id), "payment_token": "pt_123"},
        )
        assert response1.status_code == 200
        assert response1.json()["status"] == "SOLD"

        # 3. Call Confirm (2nd time) - Same lock_id
        response2 = await async_client.post(
            "/api/v1/tickets/confirm",
            json={"lock_id": str(lock_id), "payment_token": "pt_123"},
        )
        assert response2.status_code == 200  # Idempotent success
        assert response2.json()["status"] == "SOLD"

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_cancel_reservation_idempotency_integration(
    async_client: AsyncClient, db_session, default_event
):
    app.dependency_overrides[get_db] = lambda: db_session

    try:
        # 1. Create a RESERVED ticket
        lock_id = uuid4()
        ticket = Ticket(
            event_id=default_event.id,
            seat_number="B2",
            status=TicketStatus.RESERVED,
            lock_id=lock_id,
        )
        db_session.add(ticket)
        await db_session.commit()

        # 2. Call Cancel (1st time)
        response1 = await async_client.post(
            "/api/v1/tickets/cancel", json={"lock_id": str(lock_id)}
        )
        assert response1.status_code == 200
        assert response1.json()["status"] == "AVAILABLE"

        # 3. Call Cancel (2nd time)
        response2 = await async_client.post(
            "/api/v1/tickets/cancel", json={"lock_id": str(lock_id)}
        )
        assert (
            response2.status_code == 404
        )  # Idempotent result (Already cancelled -> Not Found)

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_confirm_booking_concurrency(async_client: AsyncClient, session_factory):
    async def override_get_db():
        async with session_factory() as session:
            yield session
            await session.commit()

    app.dependency_overrides[get_db] = override_get_db

    try:
        lock_id = uuid4()
        ticket_id = None

        # Seed
        async with session_factory() as session:
            event = Event(
                name="Test", date=datetime(2026, 1, 1, tzinfo=timezone.utc), venue="V"
            )
            session.add(event)
            await session.flush()
            ticket = Ticket(
                event_id=event.id,
                seat_number="C1",
                status=TicketStatus.RESERVED,
                lock_id=lock_id,
            )
            session.add(ticket)
            await session.commit()
            await session.refresh(ticket)
            ticket_id = ticket.id

        # Launch two requests concurrently
        async def call_confirm():
            return await async_client.post(
                "/api/v1/tickets/confirm",
                json={"lock_id": str(lock_id), "payment_token": "pt_race"},
            )

        results = await asyncio.gather(call_confirm(), call_confirm())

        # Both should be 200 OK
        assert results[0].status_code == 200
        assert results[1].status_code == 200

        # Verify status is SOLD
        async with session_factory() as session:
            t = await session.get(Ticket, ticket_id)
            assert t.status == TicketStatus.SOLD

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_cancel_reservation_concurrency(async_client: AsyncClient, session_factory):
    async def override_get_db():
        async with session_factory() as session:
            yield session
            await session.commit()

    app.dependency_overrides[get_db] = override_get_db
    try:
        lock_id = uuid4()
        ticket_id = None

        # Seed
        async with session_factory() as session:
            event = Event(
                name="Test", date=datetime(2026, 1, 1, tzinfo=timezone.utc), venue="V"
            )
            session.add(event)
            await session.flush()
            ticket = Ticket(
                event_id=event.id,
                seat_number="D1",
                status=TicketStatus.RESERVED,
                lock_id=lock_id,
            )
            session.add(ticket)
            await session.commit()
            await session.refresh(ticket)
            ticket_id = ticket.id

        # Launch two requests concurrently
        async def call_cancel():
            return await async_client.post(
                "/api/v1/tickets/cancel", json={"lock_id": str(lock_id)}
            )

        results = await asyncio.gather(call_cancel(), call_cancel())

        # One 200, one 404 (due to lock clearing)
        status_codes = sorted([r.status_code for r in results])
        assert status_codes == [200, 404]

        # Verify status is AVAILABLE
        async with session_factory() as session:
            t = await session.get(Ticket, ticket_id)
            assert t.status == TicketStatus.AVAILABLE
            assert t.lock_id is None

    finally:
        app.dependency_overrides = {}
