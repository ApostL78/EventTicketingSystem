from datetime import timedelta
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.api.deps import get_event_service
from app.core.security import create_access_token
from app.main import app


ADMIN_ENDPOINTS = [
    (
        "POST",
        "/api/v1/admin/events",
        {"name": "E", "date": "2026-06-15T20:00:00Z", "venue": "V", "seats": ["A1"]},
    ),
    ("GET", "/api/v1/admin/events", None),
    ("GET", "/api/v1/admin/events/1", None),
    ("GET", "/api/v1/admin/events/1/stats", None),
    (
        "POST",
        "/api/v1/admin/locks/release",
        {"lock_id": "00000000-0000-0000-0000-000000000001"},
    ),
]


def _make_admin_token() -> str:
    return create_access_token({"sub": "admin", "scope": "admin"})


def _make_non_admin_token() -> str:
    return create_access_token({"sub": "user", "scope": "viewer"})


def _make_expired_token() -> str:
    return create_access_token(
        {"sub": "admin", "scope": "admin"},
        expires_delta=timedelta(seconds=-1),
    )


async def _request(client: AsyncClient, method: str, url: str, json=None, headers=None):
    return await client.request(method, url, json=json, headers=headers)


@pytest.mark.asyncio
@pytest.mark.parametrize("method,url,body", ADMIN_ENDPOINTS)
async def test_admin_endpoint_rejects_no_token(
    async_client: AsyncClient, method: str, url: str, body
):
    response = await _request(async_client, method, url, json=body)
    assert response.status_code == 401
    data = response.json()
    assert data["error_code"] == "NOT_AUTHENTICATED"


@pytest.mark.asyncio
@pytest.mark.parametrize("method,url,body", ADMIN_ENDPOINTS)
async def test_admin_endpoint_rejects_invalid_token(
    async_client: AsyncClient, method: str, url: str, body
):
    headers = {"Authorization": "Bearer invalid.token.here"}
    response = await _request(async_client, method, url, json=body, headers=headers)
    assert response.status_code == 401
    data = response.json()
    assert data["detail"] == "Invalid token"
    assert data["error_code"] == "INVALID_TOKEN"


@pytest.mark.asyncio
@pytest.mark.parametrize("method,url,body", ADMIN_ENDPOINTS)
async def test_admin_endpoint_rejects_expired_token(
    async_client: AsyncClient, method: str, url: str, body
):
    headers = {"Authorization": f"Bearer {_make_expired_token()}"}
    response = await _request(async_client, method, url, json=body, headers=headers)
    assert response.status_code == 401
    data = response.json()
    assert data["detail"] == "Token expired"
    assert data["error_code"] == "TOKEN_EXPIRED"


@pytest.mark.asyncio
@pytest.mark.parametrize("method,url,body", ADMIN_ENDPOINTS)
async def test_admin_endpoint_rejects_wrong_scope(
    async_client: AsyncClient, method: str, url: str, body
):
    headers = {"Authorization": f"Bearer {_make_non_admin_token()}"}
    response = await _request(async_client, method, url, json=body, headers=headers)
    assert response.status_code == 403
    data = response.json()
    assert data["detail"] == "Insufficient permissions"
    assert data["error_code"] == "INSUFFICIENT_SCOPE"


@pytest.mark.asyncio
async def test_admin_endpoint_accepts_valid_token(async_client: AsyncClient):
    """Valid admin token passes the auth guard (not 401/403)."""
    from app.schemas.event_schema import EventListResponse

    mock_service = AsyncMock()
    mock_service.list_events.return_value = EventListResponse(
        items=[], total=0, skip=0, limit=20
    )
    app.dependency_overrides[get_event_service] = lambda: mock_service

    try:
        headers = {"Authorization": f"Bearer {_make_admin_token()}"}
        response = await async_client.get("/api/v1/admin/events", headers=headers)
        assert response.status_code == 200
    finally:
        app.dependency_overrides = {}
