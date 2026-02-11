from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.deps import get_current_admin
from app.core.database import get_db
from app.main import app
from app.models.event import Event
from app.models.ticket import Ticket, TicketStatus
from app.repositories.ticket_repository import TicketRepository


def _override_admin_auth():
    return {"sub": "admin", "scope": "admin"}


@pytest.mark.asyncio
async def test_force_release_reserved_ticket_integration(
    async_client: AsyncClient, db_session: AsyncSession, default_event: Event
):
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        lock_id = uuid4()
        ticket = Ticket(
            event_id=default_event.id,
            seat_number="A1",
            status=TicketStatus.RESERVED,
            lock_id=lock_id,
            lock_expires_at=datetime.now(UTC) + timedelta(minutes=5),
            idempotency_key="idem-key-1",
        )
        db_session.add(ticket)
        await db_session.commit()
        await db_session.refresh(ticket)

        response = await async_client.post(
            "/api/v1/admin/locks/release",
            json={"lock_id": str(lock_id)},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["ticket_id"] == ticket.id
        assert data["seat_number"] == "A1"
        assert data["event_id"] == default_event.id
        assert data["previous_status"] == "RESERVED"
        assert data["current_status"] == "AVAILABLE"

        await db_session.refresh(ticket)
        assert ticket.status == TicketStatus.AVAILABLE
        assert ticket.lock_id is None
        assert ticket.lock_expires_at is None
        assert ticket.idempotency_key is None

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_force_release_already_released_ticket(
    async_client: AsyncClient, db_session: AsyncSession, default_event: Event
):
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        ticket = Ticket(
            event_id=default_event.id,
            seat_number="B1",
            status=TicketStatus.AVAILABLE,
        )
        db_session.add(ticket)
        await db_session.commit()

        response = await async_client.post(
            "/api/v1/admin/locks/release",
            json={"lock_id": str(uuid4())},
        )

        assert response.status_code == 404
        data = response.json()
        assert data["error_code"] == "LOCK_NOT_FOUND"

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_force_release_sold_ticket(
    async_client: AsyncClient, db_session: AsyncSession, default_event: Event
):
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        lock_id = uuid4()
        ticket = Ticket(
            event_id=default_event.id,
            seat_number="C1",
            status=TicketStatus.SOLD,
            lock_id=lock_id,
        )
        db_session.add(ticket)
        await db_session.commit()

        response = await async_client.post(
            "/api/v1/admin/locks/release",
            json={"lock_id": str(lock_id)},
        )

        assert response.status_code == 404
        data = response.json()
        assert data["error_code"] == "LOCK_NOT_FOUND"

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_force_release_nonexistent_lock_id(
    async_client: AsyncClient, db_session: AsyncSession
):
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.post(
            "/api/v1/admin/locks/release",
            json={"lock_id": str(uuid4())},
        )

        assert response.status_code == 404
        data = response.json()
        assert data["error_code"] == "LOCK_NOT_FOUND"

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_concurrent_force_release_safe(session_factory: async_sessionmaker):
    """Verify FOR UPDATE NOWAIT: one session succeeds, the other gets OperationalError."""
    async with session_factory() as setup_session:
        event = Event(
            name="Concurrency Event",
            date=datetime(2026, 6, 15, 20, 0, tzinfo=UTC),
            venue="Test Venue",
        )
        setup_session.add(event)
        await setup_session.flush()

        lock_id = uuid4()
        ticket = Ticket(
            event_id=event.id,
            seat_number="D1",
            status=TicketStatus.RESERVED,
            lock_id=lock_id,
            lock_expires_at=datetime.now(UTC) + timedelta(minutes=5),
            idempotency_key="concurrent-key",
        )
        setup_session.add(ticket)
        await setup_session.commit()

    # Session 1: acquire FOR UPDATE lock and hold it
    async with session_factory() as session1:
        query = (
            select(Ticket).where(Ticket.lock_id == lock_id).with_for_update(nowait=True)
        )
        result = await session1.execute(query)
        locked_ticket = result.scalar_one()
        assert locked_ticket is not None

        # Session 2: should fail with DBAPIError due to NOWAIT
        async with session_factory() as session2:
            repo2 = TicketRepository(session2)
            with pytest.raises(DBAPIError):
                await repo2.force_release_by_lock_id(lock_id)
            await session2.rollback()

        await session1.rollback()
