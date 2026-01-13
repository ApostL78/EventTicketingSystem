from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.ticket_repository import TicketRepository
from app.services.ticket_service import TicketService


async def get_ticket_repository(
    session: AsyncSession = Depends(get_db),
) -> TicketRepository:
    return TicketRepository(session)


async def get_ticket_service(
    repo: TicketRepository = Depends(get_ticket_repository),
) -> TicketService:
    return TicketService(repo)
