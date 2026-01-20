from fastapi import APIRouter, Depends, Header

from app.api.deps import get_ticket_service
from app.schemas.ticket_schema import (
    ErrorResponse,
    TicketReserveRequest,
    TicketResponse,
)
from app.services.ticket_service import TicketService


router = APIRouter()


@router.post(
    "/reserve",
    response_model=TicketResponse,
    summary="Reserve a specific seat",
    description=(
        "Attempt to reserve a seat by its ticket ID. "
        "Requires an idempotency key to prevent double-booking."
    ),
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Invalid request (missing headers/fields)",
        },
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        409: {
            "model": ErrorResponse,
            "description": "Ticket is already reserved or sold",
        },
        404: {"model": ErrorResponse, "description": "Ticket not found"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)
async def reserve_seat(
    request: TicketReserveRequest,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        description="Unique key to ensure idempotency of the request",
    ),
    service: TicketService = Depends(get_ticket_service),
):
    return await service.reserve_seat(
        ticket_id=request.ticket_id, idempotency_key=idempotency_key
    )
