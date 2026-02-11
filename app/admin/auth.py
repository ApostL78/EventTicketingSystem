from sqladmin.authentication import AuthenticationBackend
from sqlalchemy import select
from starlette.requests import Request
from starlette.responses import Response

from app.core.database import AsyncSessionLocal
from app.core.security import verify_password
from app.models.admin_user import AdminUser


class AdminAuth(AuthenticationBackend):
    """Session-based authentication backend for SQLAdmin panel."""

    async def login(self, request: Request) -> bool:
        form = await request.form()
        username = form.get("username")
        password = form.get("password")
        if not username or not password:
            return False

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(AdminUser).where(AdminUser.username == username)
            )
            user = result.scalar_one_or_none()

        if (
            user is None
            or not user.is_active
            or not verify_password(password, user.hashed_password)
        ):
            return False

        request.session.update({"admin_user": username})
        return True

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> Response | bool:
        username = request.session.get("admin_user")
        if not username:
            return False

        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(AdminUser).where(AdminUser.username == username)
                )
                user = result.scalar_one_or_none()
        except Exception:
            request.session.clear()
            return False

        if user is None or not user.is_active:
            request.session.clear()
            return False

        return True
