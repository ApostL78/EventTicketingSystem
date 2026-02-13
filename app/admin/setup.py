from fastapi import FastAPI
from sqladmin import Admin
from sqlalchemy.ext.asyncio import AsyncEngine

from app.admin.auth import AdminAuth
from app.admin.views.admin_user_admin import AdminUserAdmin
from app.admin.views.event_admin import EventAdmin
from app.admin.views.ticket_admin import TicketAdmin
from app.core.config import settings


def create_admin(app: FastAPI, engine: AsyncEngine) -> Admin:
    """Create and mount the SQLAdmin panel on the FastAPI application."""
    auth_backend = AdminAuth(secret_key=settings.SECRET_KEY)
    admin = Admin(app=app, engine=engine, authentication_backend=auth_backend)
    admin.add_view(EventAdmin)
    admin.add_view(TicketAdmin)
    admin.add_view(AdminUserAdmin)
    return admin
