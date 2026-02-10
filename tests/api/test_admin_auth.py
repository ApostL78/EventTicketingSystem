from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.api.deps import get_admin_auth_service
from app.core.exceptions import InvalidCredentialsError
from app.main import app
from app.schemas.auth_schema import TokenResponse


@pytest.mark.asyncio
async def test_login_success(async_client: AsyncClient):
    mock_service = AsyncMock()
    mock_service.authenticate.return_value = TokenResponse(
        access_token="test.jwt.token", token_type="bearer"
    )

    app.dependency_overrides[get_admin_auth_service] = lambda: mock_service

    try:
        response = await async_client.post(
            "/api/v1/admin/login",
            json={"username": "admin", "password": "secret"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["access_token"] == "test.jwt.token"
        assert data["token_type"] == "bearer"
        mock_service.authenticate.assert_called_once_with("admin", "secret")
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_login_invalid_credentials(async_client: AsyncClient):
    mock_service = AsyncMock()
    mock_service.authenticate.side_effect = InvalidCredentialsError()

    app.dependency_overrides[get_admin_auth_service] = lambda: mock_service

    try:
        response = await async_client.post(
            "/api/v1/admin/login",
            json={"username": "admin", "password": "wrong"},
        )

        assert response.status_code == 401
        data = response.json()
        assert data["detail"] == "Invalid credentials"
        assert data["error_code"] == "INVALID_CREDENTIALS"
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_login_missing_username(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/admin/login",
        json={"password": "secret"},
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_missing_password(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/admin/login",
        json={"username": "admin"},
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_empty_body(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/admin/login",
        json={},
    )

    assert response.status_code == 422
