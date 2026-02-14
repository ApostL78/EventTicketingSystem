from pathlib import Path

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine

from app.admin.auth import AdminAuth
from app.admin.dashboard import CustomAdmin
from app.admin.views.admin_user_admin import AdminUserAdmin
from app.admin.views.event_admin import EventAdmin
from app.admin.views.ticket_admin import TicketAdmin
from app.core.config import settings


_TEMPLATES_DIR = str(
    Path(__file__).resolve().parent.parent.parent / "templates" / "admin"
)


def create_admin(app: FastAPI, engine: AsyncEngine) -> CustomAdmin:
    """Create and mount the SQLAdmin panel on the FastAPI application."""
    auth_backend = AdminAuth(secret_key=settings.SECRET_KEY)
    admin = CustomAdmin(
        app=app,
        engine=engine,
        authentication_backend=auth_backend,
        templates_dir=_TEMPLATES_DIR,
    )
    admin.add_view(EventAdmin)
    admin.add_view(TicketAdmin)
    admin.add_view(AdminUserAdmin)
    return admin
