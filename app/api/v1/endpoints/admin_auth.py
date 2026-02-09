from typing import Any

from fastapi import APIRouter, Depends
from fastapi import status as http_status
from fastapi.responses import JSONResponse

from app.api.deps import get_admin_auth_service
from app.core.exceptions import InvalidCredentialsError
from app.schemas.auth_schema import AdminLoginRequest, TokenResponse
from app.services.admin_auth_service import AdminAuthService


router = APIRouter()


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=http_status.HTTP_200_OK,
    summary="Admin login",
    description="Authenticate with admin credentials and receive a JWT.",
    responses={
        401: {"description": "Invalid credentials"},
    },
)
async def admin_login(
    request: AdminLoginRequest,
    service: AdminAuthService = Depends(get_admin_auth_service),
) -> Any:
    try:
        return await service.authenticate(request.username, request.password)
    except InvalidCredentialsError:
        return JSONResponse(
            status_code=http_status.HTTP_401_UNAUTHORIZED,
            content={
                "detail": "Invalid credentials",
                "error_code": "INVALID_CREDENTIALS",
            },
        )
