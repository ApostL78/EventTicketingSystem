from fastapi import Depends
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import InvalidTokenError, TokenExpiredError
from app.core.security import verify_token
from app.repositories.admin_repository import AdminRepository
from app.repositories.event_repository import EventRepository
from app.repositories.ticket_repository import TicketRepository
from app.services.admin_auth_service import AdminAuthService
from app.services.event_service import EventService
from app.services.ticket_service import TicketService


security = HTTPBearer(auto_error=False)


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


async def get_admin_repository(
    session: AsyncSession = Depends(get_db),
) -> AdminRepository:
    return AdminRepository(session)


async def get_admin_auth_service(
    repo: AdminRepository = Depends(get_admin_repository),
) -> AdminAuthService:
    return AdminAuthService(repo)


class AuthFailure(Exception):
    def __init__(self, status_code: int, detail: str, error_code: str) -> None:
        super().__init__(detail)
        self.response = JSONResponse(
            status_code=status_code,
            content={"detail": detail, "error_code": error_code},
            headers={"WWW-Authenticate": "Bearer"} if status_code == 401 else None,
        )


async def get_current_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> dict:
    if credentials is None:
        raise AuthFailure(401, "Not authenticated", "NOT_AUTHENTICATED")
    try:
        payload = verify_token(credentials.credentials)
    except TokenExpiredError:
        raise AuthFailure(401, "Token expired", "TOKEN_EXPIRED")
    except InvalidTokenError:
        raise AuthFailure(401, "Invalid token", "INVALID_TOKEN")
    if payload.get("scope") != "admin":
        raise AuthFailure(403, "Insufficient permissions", "INSUFFICIENT_SCOPE")
    return payload
