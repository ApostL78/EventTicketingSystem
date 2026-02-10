import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import hash_password
from app.main import app
from app.models.admin_user import AdminUser


def _override_db(db_session):
    async def _get():
        yield db_session

    return _get


@pytest.mark.asyncio
async def test_full_login_and_access_flow(
    async_client: AsyncClient, db_session: AsyncSession
):
    """Full flow: login → get token → call admin endpoint → success."""
    app.dependency_overrides[get_db] = _override_db(db_session)

    try:
        admin = AdminUser(
            username="testadmin",
            hashed_password=hash_password("testpassword"),
        )
        db_session.add(admin)
        await db_session.commit()

        # Login
        login_response = await async_client.post(
            "/api/v1/admin/login",
            json={"username": "testadmin", "password": "testpassword"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        assert login_response.json()["token_type"] == "bearer"

        # Access admin endpoint with token
        headers = {"Authorization": f"Bearer {token}"}
        events_response = await async_client.get("/api/v1/admin/events", headers=headers)
        assert events_response.status_code == 200

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_admin_endpoint_without_token_returns_401(
    async_client: AsyncClient, db_session: AsyncSession
):
    """Call admin endpoint without token → 401."""
    app.dependency_overrides[get_db] = _override_db(db_session)

    try:
        response = await async_client.get("/api/v1/admin/events")
        assert response.status_code == 401
    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_login_wrong_password_returns_401(
    async_client: AsyncClient, db_session: AsyncSession
):
    """Login with wrong password → 401."""
    app.dependency_overrides[get_db] = _override_db(db_session)

    try:
        admin = AdminUser(
            username="wrongpwadmin",
            hashed_password=hash_password("correctpassword"),
        )
        db_session.add(admin)
        await db_session.commit()

        response = await async_client.post(
            "/api/v1/admin/login",
            json={"username": "wrongpwadmin", "password": "wrongpassword"},
        )
        assert response.status_code == 401
        data = response.json()
        assert data["detail"] == "Invalid credentials"
        assert data["error_code"] == "INVALID_CREDENTIALS"

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_login_unknown_user_returns_401(
    async_client: AsyncClient, db_session: AsyncSession
):
    """Login with nonexistent user → 401."""
    app.dependency_overrides[get_db] = _override_db(db_session)

    try:
        response = await async_client.post(
            "/api/v1/admin/login",
            json={"username": "ghost", "password": "password"},
        )
        assert response.status_code == 401
        data = response.json()
        assert data["error_code"] == "INVALID_CREDENTIALS"

    finally:
        app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_token_payload_contains_expected_claims(
    async_client: AsyncClient, db_session: AsyncSession
):
    """JWT must contain sub and scope=admin."""
    app.dependency_overrides[get_db] = _override_db(db_session)

    try:
        admin = AdminUser(
            username="claimsadmin",
            hashed_password=hash_password("claimspassword"),
        )
        db_session.add(admin)
        await db_session.commit()

        response = await async_client.post(
            "/api/v1/admin/login",
            json={"username": "claimsadmin", "password": "claimspassword"},
        )
        assert response.status_code == 200
        token = response.json()["access_token"]

        from jose import jwt as jose_jwt

        from app.core.config import settings

        payload = jose_jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        assert payload["sub"] == "claimsadmin"
        assert payload["scope"] == "admin"
        assert "exp" in payload

    finally:
        app.dependency_overrides = {}
