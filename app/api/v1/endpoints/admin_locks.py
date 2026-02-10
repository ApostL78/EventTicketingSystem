from typing import Any

from fastapi import APIRouter, Depends
from fastapi import status as http_status
from fastapi.responses import JSONResponse

from app.api.deps import get_current_admin, get_ticket_service
from app.core.exceptions import LockNotFoundError, SeatLockConflictError
from app.schemas.ticket_schema import (
    AdminLockReleaseRequest,
    AdminLockReleaseResponse,
    ErrorResponse,
)
from app.services.ticket_service import TicketService


router = APIRouter()

_LOCK_NOT_FOUND_BODY = {"detail": "Lock not found", "error_code": "LOCK_NOT_FOUND"}
_LOCK_CONFLICT_BODY = {
    "detail": "Seat is currently being processed by another request",
    "error_code": "LOCK_CONFLICT",
}


@router.post(
    "/release",
    response_model=AdminLockReleaseResponse,
    summary="Force-release a reservation lock (Admin)",
    description=(
        "Admin override to forcibly release a seat reservation. "
        "The seat reverts to AVAILABLE immediately."
    ),
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Lock not found or ticket not in RESERVED state",
        },
        409: {
            "model": ErrorResponse,
            "description": "Seat locked by another concurrent request",
        },
        422: {"model": ErrorResponse, "description": "Invalid lock_id format"},
    },
)
async def force_release_lock(
    request: AdminLockReleaseRequest,
    service: TicketService = Depends(get_ticket_service),
    current_admin: dict = Depends(get_current_admin),
) -> Any:
    try:
        return await service.admin_force_release(request.lock_id)
    except LockNotFoundError:
        return JSONResponse(
            status_code=http_status.HTTP_404_NOT_FOUND,
            content=_LOCK_NOT_FOUND_BODY,
        )
    except SeatLockConflictError:
        return JSONResponse(
            status_code=http_status.HTTP_409_CONFLICT,
            content=_LOCK_CONFLICT_BODY,
        )
