from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.event_repository import EventRepository
from app.repositories.ticket_repository import TicketRepository
from app.services.event_service import EventService
from app.services.ticket_service import TicketService


async def get_ticket_repository(
    session: AsyncSession = Depends(get_db),
) -> TicketRepository:
    return TicketRepository(session)


async def get_ticket_service(
    repo: TicketRepository = Depends(get_ticket_repository),
) -> TicketService:
    return TicketService(repo)


async def get_event_repository(
    session: AsyncSession = Depends(get_db),
) -> EventRepository:
    return EventRepository(session)


async def get_event_service(
    event_repo: EventRepository = Depends(get_event_repository),
    ticket_repo: TicketRepository = Depends(get_ticket_repository),
) -> EventService:
    return EventService(event_repo, ticket_repo)
