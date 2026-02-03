import pytest
from httpx import AsyncClient

from app.core.database import get_db
from app.main import app
from app.models.ticket import Ticket, TicketStatus


def _override_db(db_session):
    async def _override():
        yield db_session

    return _override


@pytest.mark.asyncio
async def test_create_event_integration(async_client: AsyncClient, db_session):
    app.dependency_overrides[get_db] = _override_db(db_session)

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

        # Verify tickets in DB
        from sqlalchemy import select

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
