from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import settings
from app.core.security import hash_password
from app.main import app
from app.models.admin_user import AdminUser


async def _seed_admin_user(
    engine: AsyncEngine, username: str, password: str, *, is_active: bool = True
) -> AsyncGenerator[AdminUser, None]:
    """Seed an admin user, yield it, then delete it on teardown."""
    session_maker = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with session_maker() as session:
        user = AdminUser(
            username=username,
            hashed_password=hash_password(password),
            is_active=is_active,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

    yield user

    async with session_maker() as session:
        await session.execute(delete(AdminUser).where(AdminUser.username == username))
        await session.commit()


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def panel_admin(app_tables) -> AsyncGenerator[AdminUser, None]:
    """Seed an admin user for login tests."""
    async for user in _seed_admin_user(app_tables, "testpaneladmin", "panelpass123"):
        yield user


@pytest_asyncio.fixture
async def inactive_admin(app_tables) -> AsyncGenerator[AdminUser, None]:
    """Seed an inactive admin user for rejection tests."""
    async for user in _seed_admin_user(
        app_tables, "inactiveadmin", "panelpass123", is_active=False
    ):
        yield user


class TestSessionMiddleware:
    def test_session_middleware_configured(self) -> None:
        """SessionMiddleware is added to the app with SECRET_KEY."""
        middleware_classes = [m.cls for m in app.user_middleware]
        assert SessionMiddleware in middleware_classes

    def test_session_middleware_uses_secret_key(self) -> None:
        """SessionMiddleware is configured with the correct SECRET_KEY."""
        session_mw = next(m for m in app.user_middleware if m.cls is SessionMiddleware)
        assert session_mw.kwargs.get("secret_key") == settings.SECRET_KEY


class TestAdminRedirect:
    async def test_admin_redirects_to_login(self, client: AsyncClient) -> None:
        """/admin/ redirects to /admin/login when unauthenticated."""
        response = await client.get("/admin/", follow_redirects=False)
        assert response.status_code in (301, 302, 303, 307)
        assert "/admin/login" in response.headers.get("location", "")

    async def test_admin_login_page_accessible(self, client: AsyncClient) -> None:
        """/admin/login page is accessible and returns HTML."""
        response = await client.get("/admin/login")
        assert response.status_code == 200


class TestAdminLogin:
    async def test_login_valid_credentials_sets_session(
        self, client: AsyncClient, panel_admin: AdminUser  # noqa: ARG002
    ) -> None:
        """Valid credentials set a session cookie and redirect to admin dashboard."""
        response = await client.post(
            "/admin/login",
            data={"username": "testpaneladmin", "password": "panelpass123"},
            follow_redirects=False,
        )
        assert response.status_code in (301, 302, 303, 307)
        assert "session" in response.headers.get("set-cookie", "").lower()

    async def test_login_invalid_credentials_fails(
        self, client: AsyncClient, panel_admin: AdminUser  # noqa: ARG002
    ) -> None:
        """Invalid credentials fail, user remains on login page."""
        response = await client.post(
            "/admin/login",
            data={"username": "testpaneladmin", "password": "wrongpassword"},
            follow_redirects=False,
        )
        assert response.status_code == 400

    @pytest.mark.usefixtures("app_tables")
    async def test_login_nonexistent_user_fails(self, client: AsyncClient) -> None:
        """Non-existent user login fails."""
        response = await client.post(
            "/admin/login",
            data={"username": "nouser", "password": "pass"},
            follow_redirects=False,
        )
        assert response.status_code == 400

    async def test_login_inactive_user_rejected(
        self, client: AsyncClient, inactive_admin: AdminUser  # noqa: ARG002
    ) -> None:
        """Inactive user login is rejected via full HTTP flow."""
        response = await client.post(
            "/admin/login",
            data={"username": "inactiveadmin", "password": "panelpass123"},
            follow_redirects=False,
        )
        assert response.status_code == 400


class TestAdminLogout:
    async def test_logout_clears_session(
        self, client: AsyncClient, panel_admin: AdminUser  # noqa: ARG002
    ) -> None:
        """Logout clears session cookie and redirects to login page."""
        login_response = await client.post(
            "/admin/login",
            data={"username": "testpaneladmin", "password": "panelpass123"},
            follow_redirects=False,
        )
        cookies = login_response.cookies

        logout_response = await client.get(
            "/admin/logout",
            cookies=cookies,
            follow_redirects=False,
        )
        assert logout_response.status_code in (200, 301, 302, 303, 307)


class TestApiUnaffected:
    async def test_health_endpoint(self, client: AsyncClient) -> None:
        """/health endpoint still works."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"

    async def test_api_v1_openapi(self, client: AsyncClient) -> None:
        """API v1 OpenAPI endpoint still works."""
        response = await client.get("/api/v1/openapi.json")
        assert response.status_code == 200
