import json
from typing import Any, Dict

import aio_pika

from app.core.config import settings


# Constants for messaging
EXCHANGE_TICKET_EVENTS = "ticket_events"
QUEUE_TICKET_EXPIRY = "ticket.reservations.expiry"
ROUTING_KEY_EXPIRED = "ticket.reservation.expired"


async def get_rabbitmq_connection() -> aio_pika.RobustConnection:
    """
    Establishes a robust connection to RabbitMQ.
    """
    if not settings.RABBITMQ_URL:
        raise ValueError("RABBITMQ_URL is not configured")
    return await aio_pika.connect_robust(settings.RABBITMQ_URL)


async def publish_delayed_message(
    exchange_name: str, routing_key: str, message_body: Dict[str, Any], delay_ms: int
) -> None:
    """
    Publishes a message to a delayed exchange.
    """
    connection = await get_rabbitmq_connection()
    async with connection:
        channel = await connection.channel()

        # Declare the delayed exchange
        # We declare it here to ensure it exists before publishing
        exchange = await channel.declare_exchange(
            exchange_name,
            type="x-delayed-message",
            durable=True,
            arguments={"x-delayed-type": "direct"},
        )

        message = aio_pika.Message(
            body=json.dumps(message_body).encode(),
            headers={"x-delay": delay_ms},
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )

        await exchange.publish(message, routing_key=routing_key)
