from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.api.deps import get_event_service
from app.core.exceptions import EventNotFoundError
from app.main import app
from app.schemas.event_schema import (
    EventDetailResponse,
    EventListResponse,
    EventResponse,
    SeatStatusCount,
)


def _mock_event_response(**kwargs) -> EventResponse:
    defaults = dict(
        id=1,
        name="Concert",
        date=datetime(2026, 6, 15, 20, 0, tzinfo=timezone.utc),
        venue="Arena",
        total_seats=3,
        created_at=datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    defaults.update(kwargs)
    return EventResponse(**defaults)


@pytest.mark.asyncio
async def test_create_event_success(async_client: AsyncClient):
    mock_service = AsyncMock()
    mock_service.create_event.return_value = _mock_event_response()

    app.dependency_overrides[get_event_service] = lambda: mock_service

    try:
        response = await async_client.post(
            "/api/v1/admin/events",
            json={
                "name": "Concert",
                "date": "2026-06-15T20:00:00Z",
                "venue": "Arena",
                "seats": ["A1", "A2", "A3"],
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["id"] == 1
        assert data["name"] == "Concert"
        assert data["total_seats"] == 3
        mock_service.create_event.assert_called_once()
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_create_event_empty_seats(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/admin/events",
        json={
            "name": "Concert",
            "date": "2026-06-15T20:00:00Z",
            "venue": "Arena",
            "seats": [],
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_event_duplicate_seats(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/admin/events",
        json={
            "name": "Concert",
            "date": "2026-06-15T20:00:00Z",
            "venue": "Arena",
            "seats": ["A1", "A1", "A2"],
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_event_empty_seat_name(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/admin/events",
        json={
            "name": "Concert",
            "date": "2026-06-15T20:00:00Z",
            "venue": "Arena",
            "seats": ["A1", "", "A2"],
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_event_success(async_client: AsyncClient):
    mock_service = AsyncMock()
    mock_service.get_event.return_value = EventDetailResponse(
        id=1,
        name="Concert",
        date=datetime(2026, 6, 15, 20, 0, tzinfo=timezone.utc),
        venue="Arena",
        total_seats=10,
        seat_counts=SeatStatusCount(available=8, reserved=1, sold=1),
        created_at=datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc),
    )

    app.dependency_overrides[get_event_service] = lambda: mock_service

    try:
        response = await async_client.get("/api/v1/admin/events/1")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 1
        assert data["seat_counts"]["available"] == 8
        assert data["seat_counts"]["reserved"] == 1
        assert data["seat_counts"]["sold"] == 1
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_get_event_not_found(async_client: AsyncClient):
    mock_service = AsyncMock()
    mock_service.get_event.side_effect = EventNotFoundError(999)

    app.dependency_overrides[get_event_service] = lambda: mock_service

    try:
        response = await async_client.get("/api/v1/admin/events/999")
        assert response.status_code == 404
        data = response.json()
        assert data["error_code"] == "EVENT_NOT_FOUND"
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_list_events_success(async_client: AsyncClient):
    mock_service = AsyncMock()
    mock_service.list_events.return_value = EventListResponse(
        items=[
            _mock_event_response(id=1, name="Event 1"),
            _mock_event_response(id=2, name="Event 2"),
        ],
        total=2,
        skip=0,
        limit=20,
    )

    app.dependency_overrides[get_event_service] = lambda: mock_service

    try:
        response = await async_client.get("/api/v1/admin/events")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_list_events_pagination(async_client: AsyncClient):
    mock_service = AsyncMock()
    mock_service.list_events.return_value = EventListResponse(
        items=[_mock_event_response(id=3, name="Event 3")],
        total=5,
        skip=2,
        limit=1,
    )

    app.dependency_overrides[get_event_service] = lambda: mock_service

    try:
        response = await async_client.get("/api/v1/admin/events?skip=2&limit=1")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert data["skip"] == 2
        assert data["limit"] == 1
        assert len(data["items"]) == 1
    finally:
        app.dependency_overrides = {}
