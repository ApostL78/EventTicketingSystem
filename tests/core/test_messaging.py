from unittest.mock import AsyncMock, patch

import pytest


# Expecting import error initially
try:
    from app.core.messaging import get_rabbitmq_connection, publish_delayed_message
except ImportError:
    pass


@pytest.mark.asyncio
async def test_get_rabbitmq_connection():
    with patch("aio_pika.connect_robust", new_callable=AsyncMock) as mock_connect:
        mock_connection = AsyncMock()
        mock_connect.return_value = mock_connection

        conn = await get_rabbitmq_connection()

        assert conn == mock_connection
        mock_connect.assert_called_once()


@pytest.mark.asyncio
async def test_publish_delayed_message():
    mock_channel = AsyncMock()
    mock_exchange = AsyncMock()
    mock_channel.declare_exchange.return_value = mock_exchange

    mock_connection = AsyncMock()
    mock_connection.channel.return_value = mock_channel

    with patch(
        "app.core.messaging.get_rabbitmq_connection", return_value=mock_connection
    ):
        await publish_delayed_message(
            exchange_name="test_exchange",
            routing_key="test_key",
            message_body={"foo": "bar"},
            delay_ms=1000,
        )

        # Verify exchange declaration
        mock_channel.declare_exchange.assert_called_with(
            "test_exchange",
            type="x-delayed-message",
            durable=True,
            arguments={"x-delayed-type": "direct"},
        )

        # Verify publish
        mock_exchange.publish.assert_called_once()
        call_args = mock_exchange.publish.call_args
        message = call_args[0][0]
        routing_key = call_args[1].get("routing_key")

        assert message.headers["x-delay"] == 1000
        assert message.body == b'{"foo": "bar"}'
        assert routing_key == "test_key"
