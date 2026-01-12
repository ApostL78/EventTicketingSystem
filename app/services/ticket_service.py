import logging
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException, status

from app.core.messaging import publish_delayed_message
from app.models.ticket import Ticket


logger = logging.getLogger(__name__)


class TicketService:
    def __init__(self, ticket_repository):
        self.ticket_repository = ticket_repository

    async def reserve_seat(self, ticket_id: int, idempotency_key: str) -> Ticket:
        # Generate a unique lock ID
        lock_id = uuid4()
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

        ticket = await self.ticket_repository.lock_seat(
            ticket_id=ticket_id,
            lock_id=lock_id,
            expires_at=expires_at,
            idempotency_key=idempotency_key,
        )

        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Seat is already reserved or does not exist.",
            )

        # If it was already reserved with the same idempotency key,
        # don't publish again.
        # If the ticket returned has a DIFFERENT lock_id than what we just
        # generated, it means it was an idempotent return.
        if str(ticket.lock_id) != str(lock_id):
            return ticket

        # Publish delayed message
        try:
            msg_body = {"ticket_id": ticket.id, "lock_id": str(lock_id)}
            await publish_delayed_message(
                exchange_name="ticket_events",
                routing_key="ticket.reservation.expired",
                message_body=msg_body,
                delay_ms=900000,  # 15 minutes
            )
        except Exception as e:
            logger.error(f"Failed to publish reservation expiration message: {e}")

        return ticket
