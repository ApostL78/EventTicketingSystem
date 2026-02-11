from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx import AsyncClient

from app.api.deps import get_current_admin, get_ticket_service
from app.core.exceptions import LockNotFoundError, SeatLockConflictError
from app.main import app
from app.schemas.ticket_schema import AdminLockReleaseResponse


def _override_admin_auth():
    return {"sub": "admin", "scope": "admin"}


@pytest.mark.asyncio
async def test_force_release_success(async_client: AsyncClient):
    mock_service = AsyncMock()
    lock_id = str(uuid4())
    mock_service.admin_force_release.return_value = AdminLockReleaseResponse(
        ticket_id=1,
        seat_number="A1",
        event_id=1,
        previous_status="RESERVED",
        current_status="AVAILABLE",
    )

    app.dependency_overrides[get_ticket_service] = lambda: mock_service
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.post(
            "/api/v1/admin/locks/release",
            json={"lock_id": lock_id},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["ticket_id"] == 1
        assert data["seat_number"] == "A1"
        assert data["event_id"] == 1
        assert data["previous_status"] == "RESERVED"
        assert data["current_status"] == "AVAILABLE"
        mock_service.admin_force_release.assert_called_once_with(lock_id)
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_force_release_lock_not_found(async_client: AsyncClient):
    mock_service = AsyncMock()
    lock_id = str(uuid4())
    mock_service.admin_force_release.side_effect = LockNotFoundError(lock_id)

    app.dependency_overrides[get_ticket_service] = lambda: mock_service
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.post(
            "/api/v1/admin/locks/release",
            json={"lock_id": lock_id},
        )

        assert response.status_code == 404
        data = response.json()
        assert data["detail"] == "Lock not found"
        assert data["error_code"] == "LOCK_NOT_FOUND"
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_force_release_invalid_uuid(async_client: AsyncClient):
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.post(
            "/api/v1/admin/locks/release",
            json={"lock_id": "not-a-valid-uuid"},
        )

        assert response.status_code == 422
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_force_release_missing_lock_id(async_client: AsyncClient):
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.post(
            "/api/v1/admin/locks/release",
            json={},
        )

        assert response.status_code == 422
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_force_release_conflict(async_client: AsyncClient):
    mock_service = AsyncMock()
    lock_id = str(uuid4())
    mock_service.admin_force_release.side_effect = SeatLockConflictError(lock_id)

    app.dependency_overrides[get_ticket_service] = lambda: mock_service
    app.dependency_overrides[get_current_admin] = _override_admin_auth

    try:
        response = await async_client.post(
            "/api/v1/admin/locks/release",
            json={"lock_id": lock_id},
        )

        assert response.status_code == 409
        data = response.json()
        assert data["error_code"] == "LOCK_CONFLICT"
    finally:
        app.dependency_overrides = {}
