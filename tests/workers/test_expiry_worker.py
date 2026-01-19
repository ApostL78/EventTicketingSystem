import json
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.services.ticket_service import ReleaseResult
from app.workers.expiry_worker import process_message


@pytest.mark.asyncio
async def test_process_message_success():
    # Setup mocks
    mock_service = AsyncMock()
    mock_service.release_seat_if_reserved.return_value = ReleaseResult.RELEASED

    ticket_id = 123
    lock_id = str(uuid4())
    body = json.dumps({"ticket_id": ticket_id, "lock_id": lock_id}).encode()

    mock_message = MagicMock()
    mock_message.body = body

    process_cm = AsyncMock()
    mock_message.process.return_value = process_cm

    # Run
    await process_message(mock_message, mock_service)

    # Verify
    mock_service.release_seat_if_reserved.assert_called_once_with(ticket_id, lock_id)
    # message.process() called
    mock_message.process.assert_called_once()


@pytest.mark.asyncio
async def test_process_message_lock_mismatch():
    mock_service = AsyncMock()
    mock_service.release_seat_if_reserved.return_value = ReleaseResult.LOCK_MISMATCH

    ticket_id = 123
    lock_id = str(uuid4())
    body = json.dumps({"ticket_id": ticket_id, "lock_id": lock_id}).encode()

    mock_message = MagicMock()
    mock_message.body = body
    process_cm = AsyncMock()
    mock_message.process.return_value = process_cm

    await process_message(mock_message, mock_service)

    mock_service.release_seat_if_reserved.assert_called_once()
    # Should still complete successfully (ack)
    mock_message.process.assert_called_once()


@pytest.mark.asyncio
async def test_process_message_invalid_json():
    mock_service = AsyncMock()
    mock_message = MagicMock()
    mock_message.body = b"invalid-json"

    process_cm = AsyncMock()
    mock_message.process.return_value = process_cm

    await process_message(mock_message, mock_service)

    mock_service.release_seat_if_reserved.assert_not_called()
    process_cm.__aexit__.assert_called_once()


@pytest.mark.asyncio
async def test_process_message_service_error():
    mock_service = AsyncMock()
    mock_service.release_seat_if_reserved.side_effect = Exception("DB Error")

    ticket_id = 123
    lock_id = str(uuid4())
    body = json.dumps({"ticket_id": ticket_id, "lock_id": lock_id}).encode()

    mock_message = MagicMock()
    mock_message.body = body

    process_cm = AsyncMock()
    mock_message.process.return_value = process_cm

    # Run
    try:
        await process_message(mock_message, mock_service)
    except Exception:
        pass

    # Should have attempted to exit context manager with exception
    assert process_cm.__aexit__.call_count == 1
    args = process_cm.__aexit__.call_args[0]
    assert args[0] is not None
