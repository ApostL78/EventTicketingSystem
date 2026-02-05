import logging
from datetime import UTC, datetime, timedelta
from enum import Enum
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy.exc import DBAPIError

from app.core.config import settings
from app.core.exceptions import LockNotFoundError, SeatLockConflictError
from app.core.messaging import (
    EXCHANGE_TICKET_EVENTS,
    ROUTING_KEY_EXPIRED,
    publish_delayed_message,
)
from app.models.ticket import Ticket, TicketStatus
from app.repositories.ticket_repository import TicketRepository
from app.schemas.ticket_schema import (
    AdminLockReleaseResponse,
    BookingResponse,
    TicketResponse,
)


logger = logging.getLogger(__name__)


class ReleaseResult(str, Enum):
    RELEASED = "RELEASED"
    NOT_FOUND = "NOT_FOUND"
    NOT_RESERVED = "NOT_RESERVED"
    LOCK_MISMATCH = "LOCK_MISMATCH"
    ALREADY_PROCESSED = "ALREADY_PROCESSED"


class TicketService:
    def __init__(self, ticket_repository: TicketRepository):
        self.ticket_repository = ticket_repository

    async def admin_force_release(self, lock_id: str) -> AdminLockReleaseResponse:
        try:
            lock_uuid = UUID(lock_id)
        except (ValueError, AttributeError) as e:
            logger.warning("admin_force_release: invalid lock_id format: %s", lock_id)
            raise ValueError(f"Invalid lock_id format: {lock_id}") from e

        try:
            ticket = await self.ticket_repository.force_release_by_lock_id(lock_uuid)
        except DBAPIError as e:
            logger.warning("admin_force_release: lock contention for lock_id=%s", lock_id)
            raise SeatLockConflictError(lock_id) from e

        if ticket is None:
            logger.warning("admin_force_release: lock not found lock_id=%s", lock_id)
            raise LockNotFoundError(lock_id)

        await self.ticket_repository.session.commit()

        logger.info(
            "admin_force_release: released lock_id=%s ticket_id=%d seat=%s event_id=%d",
            lock_id,
            ticket.id,
            ticket.seat_number,
            ticket.event_id,
        )

        return AdminLockReleaseResponse(
            ticket_id=ticket.id,
            seat_number=ticket.seat_number,
            event_id=ticket.event_id,
            previous_status="RESERVED",
            current_status=ticket.status.value,
        )

    async def cancel_reservation(self, lock_id: str) -> TicketResponse:
        try:
            lock_uuid = UUID(lock_id)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid lock_id format"
            ) from e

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
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid lock_id format"
            ) from e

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
        lock_id = uuid4()
        expires_at = datetime.now(UTC) + timedelta(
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
            logger.error("Failed to publish reservation expiration message: %s", e)

        return ticket

    async def release_seat_if_reserved(
        self, ticket_id: int, lock_id: str
    ) -> ReleaseResult:
        try:
            lock_uuid = UUID(lock_id)
        except ValueError:
            logger.warning("Invalid lock_id format: %s", lock_id)
            return ReleaseResult.NOT_FOUND

        released_ticket = await self.ticket_repository.release_seat(ticket_id, lock_uuid)
        if released_ticket:
            return ReleaseResult.RELEASED

        # Investigate why release failed (for diagnostic logging)
        ticket = await self.ticket_repository.get_by_id(ticket_id)

        if not ticket:
            return ReleaseResult.NOT_FOUND

        if ticket.status != TicketStatus.RESERVED:
            return ReleaseResult.NOT_RESERVED

        if ticket.lock_id != lock_uuid:
            return ReleaseResult.LOCK_MISMATCH

        return ReleaseResult.ALREADY_PROCESSED
