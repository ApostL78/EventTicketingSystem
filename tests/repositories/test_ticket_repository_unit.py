import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ticket import Ticket
from app.repositories.ticket_repository import TicketRepository


@pytest.mark.asyncio
async def test_get_by_lock_id_mocked():
    # Mock session
    mock_session = AsyncMock(spec=AsyncSession)

    # Mock return value
    lock_id = uuid.uuid4()
    expected_ticket = Ticket(id=1, lock_id=lock_id)

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = expected_ticket
    mock_session.execute.return_value = mock_result

    repo = TicketRepository(mock_session)
    result = await repo.get_by_lock_id(lock_id)

    assert result == expected_ticket
    # Check if execute was called
    assert mock_session.execute.called


@pytest.mark.asyncio
async def test_get_by_lock_id_with_lock_mocked():
    mock_session = AsyncMock(spec=AsyncSession)
    mock_session.execute.return_value = MagicMock()
    mock_session.execute.return_value.scalar_one_or_none.return_value = None

    repo = TicketRepository(mock_session)
    lock_id = uuid.uuid4()
    await repo.get_by_lock_id(lock_id, with_lock=True)

    # Verify execute called
    assert mock_session.execute.called
