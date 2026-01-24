from typing import Any

from fastapi import APIRouter, Depends, Header

from app.api.deps import get_ticket_service
from app.schemas.ticket_schema import (
    BookingConfirmation,
    BookingResponse,
    ErrorResponse,
    TicketCancelRequest,
    TicketReserveRequest,
    TicketResponse,
)
from app.services.ticket_service import TicketService


router = APIRouter()


@router.post(
    "/cancel",
    response_model=TicketResponse,
    summary="Cancel a reservation",
    description=(
        "Manually cancel a reservation using its lock ID. "
        "Returns 404 if already cancelled (idempotent result)."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Invalid lock ID"},
        404: {
            "model": ErrorResponse,
            "description": "Reservation not found or already cancelled",
        },
        409: {"model": ErrorResponse, "description": "Ticket not in RESERVED state"},
    },
)
async def cancel_reservation(
    request: TicketCancelRequest,
    service: TicketService = Depends(get_ticket_service),
) -> Any:
    return await service.cancel_reservation(lock_id=request.lock_id)


@router.post(
    "/confirm",
    response_model=BookingResponse,
    summary="Confirm a reservation",
    description=(
        "Confirm a reserved seat using lock_id and payment token. "
        "Idempotent: Returns 200 if already sold with matching lock."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Invalid payment token"},
        404: {"model": ErrorResponse, "description": "Reservation not found or expired"},
        409: {
            "model": ErrorResponse,
            "description": "Ticket not in RESERVED state (and lock mismatch)",
        },
    },
)
async def confirm_booking(
    confirmation: BookingConfirmation,
    service: TicketService = Depends(get_ticket_service),
) -> Any:
    return await service.confirm_booking(
        lock_id=confirmation.lock_id, payment_token=confirmation.payment_token
    )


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
