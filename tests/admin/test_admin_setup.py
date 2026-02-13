from unittest.mock import MagicMock

from fastapi import FastAPI
from sqladmin import Admin

from app.admin.auth import AdminAuth
from app.admin.setup import create_admin


class TestCreateAdmin:
    def test_returns_admin_instance(self) -> None:
        """Test create_admin returns an Admin instance."""
        test_app = FastAPI()
        mock_engine = MagicMock()
        mock_engine.dialect = MagicMock()
        mock_engine.dialect.name = "postgresql"

        admin = create_admin(test_app, mock_engine)

        assert isinstance(admin, Admin)

    def test_admin_has_authentication_backend(self) -> None:
        """Test create_admin configures authentication backend."""
        test_app = FastAPI()
        mock_engine = MagicMock()
        mock_engine.dialect = MagicMock()
        mock_engine.dialect.name = "postgresql"

        admin = create_admin(test_app, mock_engine)

        assert admin.authentication_backend is not None
        assert isinstance(admin.authentication_backend, AdminAuth)
