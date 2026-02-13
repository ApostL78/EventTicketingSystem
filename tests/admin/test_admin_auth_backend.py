from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.admin.auth import AdminAuth
from app.core.security import hash_password
from app.models.admin_user import AdminUser


@pytest.fixture
def auth_backend() -> AdminAuth:
    return AdminAuth(secret_key="test-secret-key")  # noqa: S106


def _make_request(session: dict | None = None) -> MagicMock:
    """Create a mock Request with session support."""
    request = MagicMock()
    request.session = session if session is not None else {}
    return request


def _mock_session_ctx(db_session):
    """Create a patched AsyncSessionLocal context manager returning db_session."""
    mock_ctx = AsyncMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=db_session)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)
    return mock_ctx


class TestAdminAuthLogin:
    async def test_login_valid_credentials(
        self, auth_backend: AdminAuth, db_session
    ) -> None:
        """Test login returns True for valid credentials."""
        user = AdminUser(
            username="testadmin",
            hashed_password=hash_password("testpass123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        request = _make_request()
        request.form = AsyncMock(
            return_value={"username": "testadmin", "password": "testpass123"}
        )

        with patch("app.admin.auth.AsyncSessionLocal") as mock_session_local:
            mock_session_local.return_value = _mock_session_ctx(db_session)
            result = await auth_backend.login(request)

        assert result is True
        assert request.session.get("admin_user") == "testadmin"

    async def test_login_invalid_password(
        self, auth_backend: AdminAuth, db_session
    ) -> None:
        """Test login returns False for wrong password."""
        user = AdminUser(
            username="testadmin",
            hashed_password=hash_password("testpass123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        request = _make_request()
        request.form = AsyncMock(
            return_value={"username": "testadmin", "password": "wrongpass"}
        )

        with patch("app.admin.auth.AsyncSessionLocal") as mock_session_local:
            mock_session_local.return_value = _mock_session_ctx(db_session)
            result = await auth_backend.login(request)

        assert result is False
        assert "admin_user" not in request.session

    async def test_login_nonexistent_user(
        self, auth_backend: AdminAuth, db_session
    ) -> None:
        """Test login returns False for non-existent user."""
        request = _make_request()
        request.form = AsyncMock(return_value={"username": "nouser", "password": "pass"})

        with patch("app.admin.auth.AsyncSessionLocal") as mock_session_local:
            mock_session_local.return_value = _mock_session_ctx(db_session)
            result = await auth_backend.login(request)

        assert result is False

    async def test_login_inactive_user(self, auth_backend: AdminAuth, db_session) -> None:
        """Test login returns False for inactive user."""
        user = AdminUser(
            username="inactive_admin",
            hashed_password=hash_password("testpass123"),
            is_active=False,
        )
        db_session.add(user)
        await db_session.commit()

        request = _make_request()
        request.form = AsyncMock(
            return_value={"username": "inactive_admin", "password": "testpass123"}
        )

        with patch("app.admin.auth.AsyncSessionLocal") as mock_session_local:
            mock_session_local.return_value = _mock_session_ctx(db_session)
            result = await auth_backend.login(request)

        assert result is False

    async def test_login_missing_username(self, auth_backend: AdminAuth) -> None:
        """Test login returns False when username is missing from form."""
        request = _make_request()
        request.form = AsyncMock(return_value={"password": "pass"})

        result = await auth_backend.login(request)

        assert result is False

    async def test_login_missing_password(self, auth_backend: AdminAuth) -> None:
        """Test login returns False when password is missing from form."""
        request = _make_request()
        request.form = AsyncMock(return_value={"username": "admin"})

        result = await auth_backend.login(request)

        assert result is False

    async def test_login_empty_form(self, auth_backend: AdminAuth) -> None:
        """Test login returns False when form is empty."""
        request = _make_request()
        request.form = AsyncMock(return_value={})

        result = await auth_backend.login(request)

        assert result is False


class TestAdminAuthLogout:
    async def test_logout_clears_session(self, auth_backend: AdminAuth) -> None:
        """Test logout clears session and returns True."""
        request = _make_request(session={"admin_user": "testadmin"})

        result = await auth_backend.logout(request)

        assert result is True
        assert "admin_user" not in request.session


class TestAdminAuthAuthenticate:
    async def test_authenticate_with_valid_session(
        self, auth_backend: AdminAuth, db_session
    ) -> None:
        """Test authenticate returns True when session user exists and is active."""
        user = AdminUser(
            username="testadmin",
            hashed_password=hash_password("testpass123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        request = _make_request(session={"admin_user": "testadmin"})

        with patch("app.admin.auth.AsyncSessionLocal") as mock_session_local:
            mock_session_local.return_value = _mock_session_ctx(db_session)
            result = await auth_backend.authenticate(request)

        assert result is True

    async def test_authenticate_without_session(self, auth_backend: AdminAuth) -> None:
        """Test authenticate returns False when no session."""
        request = _make_request(session={})

        result = await auth_backend.authenticate(request)

        assert result is False

    async def test_authenticate_deactivated_user(
        self, auth_backend: AdminAuth, db_session
    ) -> None:
        """Test authenticate returns False and clears session for deactivated user."""
        user = AdminUser(
            username="deactivated",
            hashed_password=hash_password("testpass123"),
            is_active=False,
        )
        db_session.add(user)
        await db_session.commit()

        request = _make_request(session={"admin_user": "deactivated"})

        with patch("app.admin.auth.AsyncSessionLocal") as mock_session_local:
            mock_session_local.return_value = _mock_session_ctx(db_session)
            result = await auth_backend.authenticate(request)

        assert result is False
        assert "admin_user" not in request.session

    async def test_authenticate_deleted_user(
        self, auth_backend: AdminAuth, db_session
    ) -> None:
        """Test authenticate returns False and clears session for deleted user."""
        request = _make_request(session={"admin_user": "deleted_user"})

        with patch("app.admin.auth.AsyncSessionLocal") as mock_session_local:
            mock_session_local.return_value = _mock_session_ctx(db_session)
            result = await auth_backend.authenticate(request)

        assert result is False
        assert "admin_user" not in request.session

    async def test_authenticate_db_error_returns_false(
        self, auth_backend: AdminAuth
    ) -> None:
        """Test authenticate returns False and clears session when DB is unavailable."""
        request = _make_request(session={"admin_user": "testadmin"})

        with patch("app.admin.auth.AsyncSessionLocal") as mock_session_local:
            mock_session = AsyncMock()
            mock_session.execute = AsyncMock(
                side_effect=Exception("DB connection refused")
            )
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
            mock_ctx.__aexit__ = AsyncMock(return_value=False)
            mock_session_local.return_value = mock_ctx

            result = await auth_backend.authenticate(request)

        assert result is False
        assert "admin_user" not in request.session
