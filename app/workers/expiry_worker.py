import asyncio
import json
import logging

import aio_pika
from aio_pika.abc import AbstractIncomingMessage

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.messaging import (
    EXCHANGE_TICKET_EVENTS,
    QUEUE_TICKET_EXPIRY,
    ROUTING_KEY_EXPIRED,
)
from app.repositories.ticket_repository import TicketRepository
from app.services.ticket_service import ReleaseResult, TicketService


logger = logging.getLogger(__name__)


async def process_message(
    message: AbstractIncomingMessage, service: TicketService
) -> None:
    async with message.process():
        try:
            body = json.loads(message.body.decode())
            ticket_id = body.get("ticket_id")
            lock_id = body.get("lock_id")

            if not ticket_id or not lock_id:
                logger.warning(f"Invalid message body: {body}")
                return

            logger.info(f"Processing expiry for ticket {ticket_id}")
            result = await service.release_seat_if_reserved(ticket_id, lock_id)

            if result == ReleaseResult.RELEASED:
                logger.info(f"Successfully released ticket {ticket_id}")
            elif result == ReleaseResult.LOCK_MISMATCH:
                logger.info(
                    f"Ignored expiry for ticket {ticket_id}: "
                    "Lock mismatch (newer reservation active)"
                )
            elif result == ReleaseResult.NOT_RESERVED:
                logger.info(
                    f"Ignored expiry for ticket {ticket_id}: "
                    "Ticket not reserved (e.g. SOLD or AVAILABLE)"
                )
            elif result == ReleaseResult.NOT_FOUND:
                logger.warning(f"Ignored expiry for ticket {ticket_id}: Ticket not found")
            else:
                logger.info(f"Ignored expiry for ticket {ticket_id}: {result}")

        except json.JSONDecodeError:
            logger.error("Failed to decode message body")
            # Automatically acked (consumed) to prevent retry loop
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            raise e  # Triggers NACK/Retry via message.process()


async def main() -> None:
    if not settings.RABBITMQ_URL:
        logger.error("RABBITMQ_URL not configured. Exiting.")
        return

    connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)

    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=10)

        # Declare exchange (must match publisher)
        exchange = await channel.declare_exchange(
            EXCHANGE_TICKET_EVENTS,
            type="x-delayed-message",
            durable=True,
            arguments={"x-delayed-type": "direct"},
        )

        # Declare queue
        queue = await channel.declare_queue(QUEUE_TICKET_EXPIRY, durable=True)

        # Bind queue
        await queue.bind(exchange, routing_key=ROUTING_KEY_EXPIRED)

        logger.info("Expiry worker started. Waiting for messages...")

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                # Per-message session isolation
                async with AsyncSessionLocal() as session:
                    try:
                        repo = TicketRepository(session)
                        service = TicketService(repo)
                        await process_message(message, service)
                        await session.commit()
                    except Exception as e:
                        # process_message might raise Exception to trigger NACK
                        # We must rollback DB
                        await session.rollback()
                        logger.error(f"Transaction rolled back due to error: {e}")
                        # Exception propagates up to queue iterator?
                        # message.process() context manager handles the NACK.
                        # But if we are inside queue iterator, we need to be careful.
                        pass


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker stopped")
