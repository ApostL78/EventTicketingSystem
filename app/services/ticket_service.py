import logging
from datetime import datetime, timedelta, timezone
from enum import Enum
from uuid import UUID, uuid4

from fastapi import HTTPException, status

from app.core.config import settings
from app.core.messaging import (
    EXCHANGE_TICKET_EVENTS,
    ROUTING_KEY_EXPIRED,
    publish_delayed_message,
)
from app.models.ticket import Ticket, TicketStatus
from app.schemas.ticket_schema import BookingResponse, TicketResponse


logger = logging.getLogger(__name__)


class ReleaseResult(str, Enum):
    RELEASED = "RELEASED"
    NOT_FOUND = "NOT_FOUND"
    NOT_RESERVED = "NOT_RESERVED"
    LOCK_MISMATCH = "LOCK_MISMATCH"
    ALREADY_PROCESSED = "ALREADY_PROCESSED"  # Generic fallback


class TicketService:
    def __init__(self, ticket_repository):
        self.ticket_repository = ticket_repository

    async def cancel_reservation(self, lock_id: str) -> TicketResponse:
        try:
            lock_uuid = UUID(lock_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid lock_id format"
            )

        ticket = await self.ticket_repository.get_by_lock_id(lock_uuid, with_lock=True)

        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reservation not found or expired",
            )

        # Idempotency check: If already available with same lock_id, return success
        if ticket.status == TicketStatus.AVAILABLE:
            return TicketResponse.model_validate(ticket)

        if ticket.status != TicketStatus.RESERVED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ticket is not in RESERVED state",
            )

        ticket.status = TicketStatus.AVAILABLE
        ticket.lock_id = None
        ticket.lock_expires_at = None
        ticket.idempotency_key = None
        await self.ticket_repository.session.commit()

        return TicketResponse.model_validate(ticket)

    async def confirm_booking(self, lock_id: str, payment_token: str) -> BookingResponse:
        if not payment_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid payment token"
            )

        try:
            lock_uuid = UUID(lock_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid lock_id format"
            )

        ticket = await self.ticket_repository.get_by_lock_id(lock_uuid, with_lock=True)

        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reservation not found or expired",
            )

        # Idempotency check: If already sold with the same lock_id, return success
        if ticket.status == TicketStatus.SOLD:
            return BookingResponse.model_validate(ticket)

        if ticket.status != TicketStatus.RESERVED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ticket is not in RESERVED state",
            )

        ticket.status = TicketStatus.SOLD
        await self.ticket_repository.session.commit()

        return BookingResponse.model_validate(ticket)

    async def reserve_seat(self, ticket_id: int, idempotency_key: str) -> Ticket:
        # Generate a unique lock ID
        lock_id = uuid4()
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.RESERVATION_EXPIRY_MINUTES
        )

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
        if str(ticket.lock_id) != str(lock_id):
            return ticket

        # Publish delayed message
        try:
            msg_body = {"ticket_id": ticket.id, "lock_id": str(lock_id)}
            delay_ms = settings.RESERVATION_EXPIRY_MINUTES * 60 * 1000
            await publish_delayed_message(
                exchange_name=EXCHANGE_TICKET_EVENTS,
                routing_key=ROUTING_KEY_EXPIRED,
                message_body=msg_body,
                delay_ms=delay_ms,
            )
        except Exception as e:
            logger.error(f"Failed to publish reservation expiration message: {e}")

        return ticket

    async def release_seat_if_reserved(
        self, ticket_id: int, lock_id: str
    ) -> ReleaseResult:
        """
        Releases a seat if it is reserved with the given lock_id.
        Returns a ReleaseResult enum indicating the outcome.
        """
        try:
            lock_uuid = UUID(lock_id)
        except ValueError:
            logger.warning(f"Invalid lock_id format: {lock_id}")
            return ReleaseResult.NOT_FOUND

        # Try to release atomically
        released_ticket = await self.ticket_repository.release_seat(ticket_id, lock_uuid)
        if released_ticket:
            return ReleaseResult.RELEASED

        # If not released, investigate why (for logging/debugging purposes)
        # Note: In high concurrency, state might change again, but this is for
        # informative logging.
        ticket = await self.ticket_repository.get_by_id(ticket_id)

        if not ticket:
            return ReleaseResult.NOT_FOUND

        if ticket.status != TicketStatus.RESERVED:
            return ReleaseResult.NOT_RESERVED  # e.g. SOLD or AVAILABLE

        if ticket.lock_id != lock_uuid:
            return ReleaseResult.LOCK_MISMATCH

        return ReleaseResult.ALREADY_PROCESSED
