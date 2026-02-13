from unittest.mock import MagicMock

from sqladmin import ModelView


class TestViewsModuleImportable:
    def test_views_package_importable(self) -> None:
        """app.admin.views package can be imported."""
        import app.admin.views  # noqa: F401


class TestEventAdmin:
    def test_event_admin_importable(self) -> None:
        """EventAdmin can be imported from views."""
        from app.admin.views.event_admin import EventAdmin

        assert issubclass(EventAdmin, ModelView)

    def test_event_admin_column_list(self) -> None:
        """EventAdmin exposes correct columns."""
        from app.admin.views.event_admin import EventAdmin

        col_names = [c.key for c in EventAdmin.column_list]
        assert "id" in col_names
        assert "name" in col_names
        assert "date" in col_names
        assert "venue" in col_names

    def test_event_admin_searchable_columns(self) -> None:
        """EventAdmin is searchable by name and venue."""
        from app.admin.views.event_admin import EventAdmin

        search_keys = [c.key for c in EventAdmin.column_searchable_list]
        assert "name" in search_keys
        assert "venue" in search_keys

    def test_event_admin_can_create_edit_not_delete(self) -> None:
        """EventAdmin allows create/edit but not delete."""
        from app.admin.views.event_admin import EventAdmin

        assert EventAdmin.can_create is True
        assert EventAdmin.can_edit is True
        assert EventAdmin.can_delete is False

    def test_event_admin_can_export(self) -> None:
        """EventAdmin allows export."""
        from app.admin.views.event_admin import EventAdmin

        assert EventAdmin.can_export is True

    def test_event_admin_category(self) -> None:
        """EventAdmin has correct category."""
        from app.admin.views.event_admin import EventAdmin

        assert EventAdmin.category == "Events"

    def test_event_admin_excludes_tickets_from_form(self) -> None:
        """EventAdmin excludes tickets relationship from form."""
        from app.admin.views.event_admin import EventAdmin

        excluded_keys = [c.key for c in EventAdmin.form_excluded_columns]
        assert "tickets" in excluded_keys

    def test_event_admin_page_size(self) -> None:
        """EventAdmin has correct page size."""
        from app.admin.views.event_admin import EventAdmin

        assert EventAdmin.page_size == 25


class TestTicketAdmin:
    def test_ticket_admin_importable(self) -> None:
        """TicketAdmin can be imported from views."""
        from app.admin.views.ticket_admin import TicketAdmin

        assert issubclass(TicketAdmin, ModelView)

    def test_ticket_admin_column_list(self) -> None:
        """TicketAdmin exposes correct columns."""
        from app.admin.views.ticket_admin import TicketAdmin

        col_names = [c.key for c in TicketAdmin.column_list]
        for col in ["id", "event_id", "seat_number", "status", "lock_id", "created_at"]:
            assert col in col_names

    def test_ticket_admin_cannot_create(self) -> None:
        """TicketAdmin disables creation."""
        from app.admin.views.ticket_admin import TicketAdmin

        assert TicketAdmin.can_create is False

    def test_ticket_admin_cannot_delete(self) -> None:
        """TicketAdmin disables deletion."""
        from app.admin.views.ticket_admin import TicketAdmin

        assert TicketAdmin.can_delete is False

    def test_ticket_admin_can_edit(self) -> None:
        """TicketAdmin allows editing."""
        from app.admin.views.ticket_admin import TicketAdmin

        assert TicketAdmin.can_edit is True

    def test_ticket_admin_can_export(self) -> None:
        """TicketAdmin allows export."""
        from app.admin.views.ticket_admin import TicketAdmin

        assert TicketAdmin.can_export is True

    def test_ticket_admin_searchable_columns(self) -> None:
        """TicketAdmin searchable by seat_number and lock_id."""
        from app.admin.views.ticket_admin import TicketAdmin

        search_keys = [c.key for c in TicketAdmin.column_searchable_list]
        assert "seat_number" in search_keys
        assert "lock_id" in search_keys

    def test_ticket_admin_filters(self) -> None:
        """TicketAdmin filterable by status and event_id."""
        from app.admin.views.ticket_admin import TicketAdmin

        filter_keys = [c.key for c in TicketAdmin.column_filters]
        assert "status" in filter_keys
        assert "event_id" in filter_keys

    def test_ticket_admin_category(self) -> None:
        """TicketAdmin has correct category."""
        from app.admin.views.ticket_admin import TicketAdmin

        assert TicketAdmin.category == "Tickets"

    def test_ticket_admin_page_size(self) -> None:
        """TicketAdmin has correct page size."""
        from app.admin.views.ticket_admin import TicketAdmin

        assert TicketAdmin.page_size == 25


class TestAdminUserAdmin:
    def test_admin_user_admin_importable(self) -> None:
        """AdminUserAdmin can be imported from views."""
        from app.admin.views.admin_user_admin import AdminUserAdmin

        assert issubclass(AdminUserAdmin, ModelView)

    def test_admin_user_admin_column_list(self) -> None:
        """AdminUserAdmin exposes correct columns (no hashed_password)."""
        from app.admin.views.admin_user_admin import AdminUserAdmin

        col_names = [c.key for c in AdminUserAdmin.column_list]
        assert "id" in col_names
        assert "username" in col_names
        assert "is_active" in col_names
        assert "created_at" in col_names
        assert "hashed_password" not in col_names

    def test_admin_user_admin_hashed_password_excluded_from_detail(self) -> None:
        """AdminUserAdmin excludes hashed_password from detail view."""
        from app.admin.views.admin_user_admin import AdminUserAdmin

        excluded_keys = [c.key for c in AdminUserAdmin.column_details_exclude_list]
        assert "hashed_password" in excluded_keys

    def test_admin_user_admin_can_create_edit_not_delete(self) -> None:
        """AdminUserAdmin allows create/edit but not delete."""
        from app.admin.views.admin_user_admin import AdminUserAdmin

        assert AdminUserAdmin.can_create is True
        assert AdminUserAdmin.can_edit is True
        assert AdminUserAdmin.can_delete is False

    def test_admin_user_admin_cannot_export(self) -> None:
        """AdminUserAdmin disables export."""
        from app.admin.views.admin_user_admin import AdminUserAdmin

        assert AdminUserAdmin.can_export is False

    def test_admin_user_admin_category(self) -> None:
        """AdminUserAdmin has correct category."""
        from app.admin.views.admin_user_admin import AdminUserAdmin

        assert AdminUserAdmin.category == "Administration"

    def test_admin_user_admin_password_label(self) -> None:
        """AdminUserAdmin shows 'Password' label instead of 'hashed_password'."""
        from app.admin.views.admin_user_admin import AdminUserAdmin

        assert AdminUserAdmin.form_args["hashed_password"]["label"] == "Password"

    def test_admin_user_admin_page_size(self) -> None:
        """AdminUserAdmin has correct page size and options."""
        from app.admin.views.admin_user_admin import AdminUserAdmin

        assert AdminUserAdmin.page_size == 25
        assert AdminUserAdmin.page_size_options == [25, 50, 100]

    def test_admin_user_admin_password_widget_masked(self) -> None:
        """AdminUserAdmin password field uses type=password for masking."""
        from app.admin.views.admin_user_admin import AdminUserAdmin

        assert AdminUserAdmin.form_widget_args["hashed_password"]["type"] == "password"


class TestAdminUserPasswordHashing:
    async def test_on_model_change_hashes_password_on_create(self) -> None:
        """on_model_change hashes plaintext password on create."""
        from app.admin.views.admin_user_admin import AdminUserAdmin
        from app.core.security import verify_password

        admin_view = AdminUserAdmin()
        data = {"hashed_password": "plaintext123"}
        mock_model = MagicMock()
        mock_request = MagicMock()

        await admin_view.on_model_change(data, mock_model, True, mock_request)

        assert data["hashed_password"] != "plaintext123"
        assert verify_password("plaintext123", data["hashed_password"])

    async def test_on_model_change_skips_empty_password_on_edit(self) -> None:
        """on_model_change keeps existing hash when password field is empty on edit."""
        from app.admin.views.admin_user_admin import AdminUserAdmin
        from app.core.security import hash_password

        existing_hash = hash_password("original_password")
        admin_view = AdminUserAdmin()
        data = {"hashed_password": ""}
        mock_model = MagicMock()
        mock_model.hashed_password = existing_hash
        mock_request = MagicMock()

        await admin_view.on_model_change(data, mock_model, False, mock_request)

        assert data["hashed_password"] == existing_hash

    async def test_on_model_change_does_not_rehash_on_edit(self) -> None:
        """on_model_change does NOT re-hash existing hash on edit."""
        from app.admin.views.admin_user_admin import AdminUserAdmin
        from app.core.security import hash_password, verify_password

        existing_hash = hash_password("mypassword")
        admin_view = AdminUserAdmin()
        data = {"hashed_password": existing_hash}
        mock_model = MagicMock()
        mock_model.hashed_password = existing_hash
        mock_request = MagicMock()

        await admin_view.on_model_change(data, mock_model, False, mock_request)

        assert data["hashed_password"] == existing_hash
        assert verify_password("mypassword", data["hashed_password"])

    async def test_on_model_change_rejects_empty_password_on_create(self) -> None:
        """on_model_change raises ValueError when creating user with empty password."""
        import pytest

        from app.admin.views.admin_user_admin import AdminUserAdmin

        admin_view = AdminUserAdmin()
        data = {"hashed_password": ""}
        mock_model = MagicMock()
        mock_request = MagicMock()

        with pytest.raises(ValueError, match="Password is required"):
            await admin_view.on_model_change(data, mock_model, True, mock_request)

    async def test_on_model_change_hashes_new_password_on_edit(self) -> None:
        """on_model_change hashes new plaintext password when changed on edit."""
        from app.admin.views.admin_user_admin import AdminUserAdmin
        from app.core.security import hash_password, verify_password

        existing_hash = hash_password("old_password")
        admin_view = AdminUserAdmin()
        data = {"hashed_password": "new_password"}
        mock_model = MagicMock()
        mock_model.hashed_password = existing_hash
        mock_request = MagicMock()

        await admin_view.on_model_change(data, mock_model, False, mock_request)

        assert data["hashed_password"] != "new_password"
        assert data["hashed_password"] != existing_hash
        assert verify_password("new_password", data["hashed_password"])


class TestViewRegistration:
    def test_views_registered_in_admin(self) -> None:
        """All 3 ModelViews are registered in admin instance."""
        from fastapi import FastAPI

        from app.admin.setup import create_admin

        test_app = FastAPI()
        mock_engine = MagicMock()
        mock_engine.dialect = MagicMock()
        mock_engine.dialect.name = "postgresql"

        admin = create_admin(test_app, mock_engine)

        view_models = [v.model for v in admin.views]
        from app.models.admin_user import AdminUser
        from app.models.event import Event
        from app.models.ticket import Ticket

        assert Event in view_models
        assert Ticket in view_models
        assert AdminUser in view_models

    def test_three_views_registered(self) -> None:
        """Exactly 3 views are registered."""
        from fastapi import FastAPI

        from app.admin.setup import create_admin

        test_app = FastAPI()
        mock_engine = MagicMock()
        mock_engine.dialect = MagicMock()
        mock_engine.dialect.name = "postgresql"

        admin = create_admin(test_app, mock_engine)

        assert len(admin.views) == 3


class TestViewsRequireAuth:
    async def test_event_list_requires_auth(self) -> None:
        """Event list view redirects to login when not authenticated."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/admin/event/list", follow_redirects=False)
            assert response.status_code in (301, 302, 303, 307)
            assert "/admin/login" in response.headers.get("location", "")

    async def test_ticket_list_requires_auth(self) -> None:
        """Ticket list view redirects to login when not authenticated."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/admin/ticket/list", follow_redirects=False)
            assert response.status_code in (301, 302, 303, 307)
            assert "/admin/login" in response.headers.get("location", "")

    async def test_admin_user_list_requires_auth(self) -> None:
        """AdminUser list view redirects to login when not authenticated."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/admin/admin-user/list", follow_redirects=False)
            assert response.status_code in (301, 302, 303, 307)
            assert "/admin/login" in response.headers.get("location", "")


class TestSidebarCategories:
    def test_categories_are_distinct(self) -> None:
        """Each view has a unique category for sidebar grouping."""
        from app.admin.views.admin_user_admin import AdminUserAdmin
        from app.admin.views.event_admin import EventAdmin
        from app.admin.views.ticket_admin import TicketAdmin

        categories = {EventAdmin.category, TicketAdmin.category, AdminUserAdmin.category}
        assert len(categories) == 3
        assert categories == {"Events", "Tickets", "Administration"}
