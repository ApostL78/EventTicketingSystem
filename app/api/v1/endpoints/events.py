from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi import status as http_status
from fastapi.responses import JSONResponse

from app.api.deps import get_current_admin, get_event_service
from app.core.exceptions import EventNotFoundError
from app.models.ticket import TicketStatus
from app.schemas.event_schema import (
    EventCreateRequest,
    EventDetailResponse,
    EventListResponse,
    EventResponse,
    EventStatsResponse,
)
from app.schemas.ticket_schema import ErrorResponse
from app.services.event_service import EventService


router = APIRouter()

_EVENT_NOT_FOUND_BODY = {"detail": "Event not found", "error_code": "EVENT_NOT_FOUND"}


def _event_not_found_response() -> JSONResponse:
    return JSONResponse(
        status_code=http_status.HTTP_404_NOT_FOUND,
        content=_EVENT_NOT_FOUND_BODY,
    )


@router.post(
    "",
    response_model=EventResponse,
    status_code=http_status.HTTP_201_CREATED,
    summary="Create a new event with seat map",
    description="Creates a new event and generates AVAILABLE tickets "
    "for every seat in the layout.",
    responses={
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def create_event(
    request: EventCreateRequest,
    service: EventService = Depends(get_event_service),
    current_admin: dict = Depends(get_current_admin),
) -> Any:
    return await service.create_event(request)


@router.get(
    "/{event_id}",
    response_model=EventDetailResponse,
    summary="Get event details",
    description="Returns event details including seat counts by status.",
    responses={
        404: {"model": ErrorResponse, "description": "Event not found"},
    },
)
async def get_event(
    event_id: int,
    service: EventService = Depends(get_event_service),
    current_admin: dict = Depends(get_current_admin),
) -> Any:
    try:
        return await service.get_event(event_id)
    except EventNotFoundError:
        return _event_not_found_response()


@router.get(
    "/{event_id}/stats",
    response_model=EventStatsResponse,
    summary="Get event seat statistics",
    description="Returns seat counts by status and a list of seats with details.",
    responses={
        404: {"model": ErrorResponse, "description": "Event not found"},
    },
)
async def get_event_stats(
    event_id: int,
    status: TicketStatus | None = Query(None, description="Filter seats by status"),
    service: EventService = Depends(get_event_service),
    current_admin: dict = Depends(get_current_admin),
) -> Any:
    try:
        return await service.get_event_stats(event_id, status_filter=status)
    except EventNotFoundError:
        return _event_not_found_response()


@router.get(
    "",
    response_model=EventListResponse,
    summary="List all events",
    description="Returns a paginated list of all events.",
)
async def list_events(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Max records to return"),
    service: EventService = Depends(get_event_service),
    current_admin: dict = Depends(get_current_admin),
) -> Any:
    return await service.list_events(skip=skip, limit=limit)
