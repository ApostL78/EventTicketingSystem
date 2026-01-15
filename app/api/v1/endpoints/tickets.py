from fastapi import APIRouter, Depends, Header

from app.api.deps import get_ticket_service
from app.schemas.ticket_schema import TicketReserveRequest, TicketResponse
from app.services.ticket_service import TicketService


router = APIRouter()


@router.post("/reserve", response_model=TicketResponse)
async def reserve_seat(
    request: TicketReserveRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    service: TicketService = Depends(get_ticket_service),
):
    return await service.reserve_seat(
        ticket_id=request.ticket_id, idempotency_key=idempotency_key
    )
