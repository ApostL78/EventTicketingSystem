from typing import Any

from sqladmin import ModelView
from starlette.requests import Request

from app.core.security import hash_password
from app.models.admin_user import AdminUser


class AdminUserAdmin(ModelView, model=AdminUser):
    column_list = [
        AdminUser.id,
        AdminUser.username,
        AdminUser.is_active,
        AdminUser.created_at,
    ]
    column_details_exclude_list = [AdminUser.hashed_password]
    form_excluded_columns = [AdminUser.created_at]

    form_args = {
        "hashed_password": {"label": "Password"},
    }
    form_widget_args = {
        "hashed_password": {"type": "password"},
    }

    can_create = True
    can_edit = True
    can_delete = False
    can_export = False

    category = "Administration"
    icon = "fa-solid fa-user-shield"

    page_size = 25
    page_size_options = [25, 50, 100]

    async def on_model_change(
        self, data: dict, model: Any, is_created: bool, request: Request
    ) -> None:
        if "hashed_password" not in data:
            return
        password = data["hashed_password"]
        if is_created:
            if not password:
                raise ValueError("Password is required when creating an admin user")
            data["hashed_password"] = hash_password(password)
        else:
            if not password:
                data["hashed_password"] = model.hashed_password
            elif password != model.hashed_password:
                data["hashed_password"] = hash_password(password)
