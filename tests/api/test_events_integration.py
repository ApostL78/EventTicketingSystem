import uuid
from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.api.deps import get_current_admin
from app.core.database import get_db
from app.main import app
from app.models.event import Event
from app.models.ticket import Ticket, TicketStatus


def _override_admin_auth():
    return {"sub": "admin", "scope": "admin"}


def _override_db(db_session):
    async def _override():
        yield db_session

    return _override


@pytest.mark.asyncio
async def test_create_event_integration(async_client: AsyncClient, db_session):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.post(
            "/api/v1/admin/events",
            json={
                "name": "Rock Concert",
                "date": "2026-06-15T20:00:00Z",
                "venue": "Main Arena",
                "seats": ["A1", "A2", "A3", "B1", "B2"],
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Rock Concert"
        assert data["venue"] == "Main Arena"
        assert data["total_seats"] == 5
        assert "id" in data

        result = await db_session.execute(
            select(Ticket).where(Ticket.event_id == data["id"])
        )
        tickets = result.scalars().all()
        assert len(tickets) == 5
        assert all(t.status == TicketStatus.AVAILABLE for t in tickets)
        seat_numbers = {t.seat_number for t in tickets}
        assert seat_numbers == {"A1", "A2", "A3", "B1", "B2"}
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_create_event_empty_seats_integration(
    async_client: AsyncClient, db_session
):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.post(
            "/api/v1/admin/events",
            json={
                "name": "Empty Event",
                "date": "2026-06-15T20:00:00Z",
                "venue": "Arena",
                "seats": [],
            },
        )
        assert response.status_code == 422
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_create_event_duplicate_seats_integration(
    async_client: AsyncClient, db_session
):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.post(
            "/api/v1/admin/events",
            json={
                "name": "Dup Event",
                "date": "2026-06-15T20:00:00Z",
                "venue": "Arena",
                "seats": ["A1", "A1"],
            },
        )
        assert response.status_code == 422
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_get_event_integration(async_client: AsyncClient, db_session):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        # Create event via API
        create_resp = await async_client.post(
            "/api/v1/admin/events",
            json={
                "name": "Jazz Night",
                "date": "2026-07-01T19:00:00Z",
                "venue": "Jazz Club",
                "seats": ["S1", "S2", "S3"],
            },
        )
        assert create_resp.status_code == 201
        event_id = create_resp.json()["id"]

        # Get event detail
        response = await async_client.get(f"/api/v1/admin/events/{event_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == event_id
        assert data["name"] == "Jazz Night"
        assert data["total_seats"] == 3
        assert data["seat_counts"]["available"] == 3
        assert data["seat_counts"]["reserved"] == 0
        assert data["seat_counts"]["sold"] == 0
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_get_event_not_found_integration(async_client: AsyncClient, db_session):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.get("/api/v1/admin/events/99999")
        assert response.status_code == 404
        data = response.json()
        assert data["error_code"] == "EVENT_NOT_FOUND"
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_list_events_integration(async_client: AsyncClient, db_session):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        # Create two events
        await async_client.post(
            "/api/v1/admin/events",
            json={
                "name": "Event 1",
                "date": "2026-08-01T18:00:00Z",
                "venue": "Venue 1",
                "seats": ["A1"],
            },
        )
        await async_client.post(
            "/api/v1/admin/events",
            json={
                "name": "Event 2",
                "date": "2026-08-02T18:00:00Z",
                "venue": "Venue 2",
                "seats": ["B1", "B2"],
            },
        )

        response = await async_client.get("/api/v1/admin/events")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_list_events_pagination_integration(async_client: AsyncClient, db_session):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        for i in range(5):
            await async_client.post(
                "/api/v1/admin/events",
                json={
                    "name": f"Event {i}",
                    "date": f"2026-09-{i + 1:02d}T18:00:00Z",
                    "venue": f"Venue {i}",
                    "seats": [f"S{i}"],
                },
            )

        response = await async_client.get("/api/v1/admin/events?skip=2&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert len(data["items"]) == 2
        assert data["skip"] == 2
        assert data["limit"] == 2
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_get_event_stats_integration(async_client: AsyncClient, db_session):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        # Create event with seats
        create_resp = await async_client.post(
            "/api/v1/admin/events",
            json={
                "name": "Stats Event",
                "date": "2026-07-01T19:00:00Z",
                "venue": "Stats Venue",
                "seats": ["A1", "A2", "A3", "B1", "B2"],
            },
        )
        assert create_resp.status_code == 201
        event_id = create_resp.json()["id"]

        lock_uuid = uuid.uuid4()
        lock_exp = datetime(2026, 7, 1, 20, 0, tzinfo=timezone.utc)
        await db_session.execute(
            update(Ticket)
            .where(Ticket.event_id == event_id, Ticket.seat_number == "A1")
            .values(
                status=TicketStatus.RESERVED,
                lock_id=lock_uuid,
                lock_expires_at=lock_exp,
            )
        )
        # Sell A2
        await db_session.execute(
            update(Ticket)
            .where(Ticket.event_id == event_id, Ticket.seat_number == "A2")
            .values(status=TicketStatus.SOLD)
        )
        await db_session.commit()

        # Get stats
        response = await async_client.get(f"/api/v1/admin/events/{event_id}/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["event_id"] == event_id
        assert data["event_name"] == "Stats Event"
        assert data["total_seats"] == 5
        assert data["seat_counts"]["available"] == 3
        assert data["seat_counts"]["reserved"] == 1
        assert data["seat_counts"]["sold"] == 1
        assert len(data["seats"]) == 5

        # Verify reserved seat has lock details
        reserved = [s for s in data["seats"] if s["status"] == "RESERVED"]
        assert len(reserved) == 1
        assert reserved[0]["seat_number"] == "A1"
        assert reserved[0]["lock_id"] == str(lock_uuid)
        assert reserved[0]["lock_expires_at"] is not None

        # Verify AVAILABLE/SOLD seats have null lock fields
        available = [s for s in data["seats"] if s["status"] == "AVAILABLE"]
        for seat in available:
            assert seat["lock_id"] is None
            assert seat["lock_expires_at"] is None
        sold = [s for s in data["seats"] if s["status"] == "SOLD"]
        for seat in sold:
            assert seat["lock_id"] is None
            assert seat["lock_expires_at"] is None
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_get_event_stats_status_filter_integration(
    async_client: AsyncClient, db_session
):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        create_resp = await async_client.post(
            "/api/v1/admin/events",
            json={
                "name": "Filter Event",
                "date": "2026-07-01T19:00:00Z",
                "venue": "Filter Venue",
                "seats": ["A1", "A2", "A3"],
            },
        )
        assert create_resp.status_code == 201
        event_id = create_resp.json()["id"]

        await db_session.execute(
            update(Ticket)
            .where(Ticket.event_id == event_id, Ticket.seat_number == "A1")
            .values(status=TicketStatus.RESERVED)
        )
        await db_session.commit()

        # Get stats filtered by RESERVED
        response = await async_client.get(
            f"/api/v1/admin/events/{event_id}/stats?status=RESERVED"
        )
        assert response.status_code == 200
        data = response.json()
        # Counts still reflect ALL seats
        assert data["total_seats"] == 3
        assert data["seat_counts"]["available"] == 2
        assert data["seat_counts"]["reserved"] == 1
        # But seats list only shows reserved
        assert len(data["seats"]) == 1
        assert data["seats"][0]["status"] == "RESERVED"
        assert data["seats"][0]["seat_number"] == "A1"
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_get_event_stats_not_found_integration(
    async_client: AsyncClient, db_session
):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.get("/api/v1/admin/events/99999/stats")
        assert response.status_code == 404
        data = response.json()
        assert data["error_code"] == "EVENT_NOT_FOUND"
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_get_event_stats_empty_event_integration(
    async_client: AsyncClient, db_session
):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        event = Event(
            name="Empty Stats Event",
            date=datetime(2026, 7, 1, 19, 0, tzinfo=timezone.utc),
            venue="Empty Venue",
        )
        db_session.add(event)
        await db_session.flush()
        await db_session.refresh(event)
        await db_session.commit()

        response = await async_client.get(f"/api/v1/admin/events/{event.id}/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["total_seats"] == 0
        assert data["seat_counts"]["available"] == 0
        assert data["seat_counts"]["reserved"] == 0
        assert data["seat_counts"]["sold"] == 0
        assert data["seats"] == []
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_get_event_stats_invalid_status_integration(
    async_client: AsyncClient, db_session
):
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.get("/api/v1/admin/events/1/stats?status=INVALID")
        assert response.status_code == 422
    finally:
        app.dependency_overrides = {}
