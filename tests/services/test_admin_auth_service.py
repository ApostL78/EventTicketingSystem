from unittest.mock import AsyncMock

import pytest

from app.core.exceptions import InvalidCredentialsError
from app.core.security import hash_password
from app.models.admin_user import AdminUser
from app.services.admin_auth_service import AdminAuthService


@pytest.fixture
def mock_repo():
    return AsyncMock()


@pytest.fixture
def service(mock_repo):
    return AdminAuthService(mock_repo)


@pytest.mark.asyncio
async def test_authenticate_success(service, mock_repo):
    mock_repo.get_by_username.return_value = AdminUser(
        id=1,
        username="admin",
        hashed_password=hash_password("secret"),
        is_active=True,
    )

    result = await service.authenticate("admin", "secret")

    assert result.access_token
    assert result.token_type == "bearer"
    mock_repo.get_by_username.assert_called_once_with("admin")


@pytest.mark.asyncio
async def test_authenticate_wrong_password(service, mock_repo):
    mock_repo.get_by_username.return_value = AdminUser(
        id=1,
        username="admin",
        hashed_password=hash_password("correct_password"),
        is_active=True,
    )

    with pytest.raises(InvalidCredentialsError):
        await service.authenticate("admin", "wrong_password")


@pytest.mark.asyncio
async def test_authenticate_unknown_user(service, mock_repo):
    mock_repo.get_by_username.return_value = None

    with pytest.raises(InvalidCredentialsError):
        await service.authenticate("nonexistent", "password")


@pytest.mark.asyncio
async def test_authenticate_inactive_user(service, mock_repo):
    mock_repo.get_by_username.return_value = AdminUser(
        id=1,
        username="admin",
        hashed_password=hash_password("secret"),
        is_active=False,
    )

    with pytest.raises(InvalidCredentialsError):
        await service.authenticate("admin", "secret")
