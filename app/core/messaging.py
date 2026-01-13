import json
import os
from typing import Any, Dict

import aio_pika


# Get configuration from environment or defaults
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")


async def get_rabbitmq_connection() -> aio_pika.RobustConnection:
    """
    Establishes a robust connection to RabbitMQ.
    """
    return await aio_pika.connect_robust(RABBITMQ_URL)


async def publish_delayed_message(
    exchange_name: str, routing_key: str, message_body: Dict[str, Any], delay_ms: int
) -> None:
    """
    Publishes a message to a delayed exchange.

    Args:
        exchange_name: Name of the exchange (e.g. 'delayed_exchange').
        routing_key: Routing key for the message.
        message_body: Dictionary to be JSON encoded as message body.
        delay_ms: Delay in milliseconds.
    """
    connection = await get_rabbitmq_connection()
    async with connection:
        channel = await connection.channel()

        # Declare the delayed exchange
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
