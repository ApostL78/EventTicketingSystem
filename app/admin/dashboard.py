from sqladmin import Admin
from sqladmin.authentication import login_required
from sqlalchemy import func, select
from starlette.requests import Request
from starlette.responses import Response

from app.core.database import AsyncSessionLocal
from app.models.event import Event
from app.models.ticket import Ticket, TicketStatus


class CustomAdmin(Admin):
    """Admin subclass with a custom dashboard showing aggregate statistics."""

    @login_required
    async def index(self, request: Request) -> Response:
        async with AsyncSessionLocal() as session:
            total_events = (
                await session.execute(select(func.count(Event.id)))
            ).scalar() or 0

            total_tickets = (
                await session.execute(select(func.count(Ticket.id)))
            ).scalar() or 0

            status_rows = (
                await session.execute(
                    select(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status)
                )
            ).all()
            by_status = {s.value: 0 for s in TicketStatus}
            for status, count in status_rows:
                by_status[status.value] = count

            recent_events_rows = (
                await session.execute(
                    select(Event, func.count(Ticket.id).label("ticket_count"))
                    .outerjoin(Ticket)
                    .group_by(Event.id)
                    .order_by(Event.created_at.desc())
                    .limit(10)
                )
            ).all()

        recent_events = [
            {"event": event, "ticket_count": ticket_count}
            for event, ticket_count in recent_events_rows
        ]

        context = {
            "total_events": total_events,
            "total_tickets": total_tickets,
            "by_status": by_status,
            "recent_events": recent_events,
        }
        return await self.templates.TemplateResponse(request, "dashboard.html", context)
