from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy.exc import DBAPIError

from app.core.exceptions import LockNotFoundError, SeatLockConflictError
from app.models.ticket import Ticket, TicketStatus
from app.services.ticket_service import TicketService


@pytest.fixture
def mock_repo():
    repo = AsyncMock()
    repo.session = AsyncMock()
    return repo


@pytest.fixture
def service(mock_repo):
    return TicketService(mock_repo)


@pytest.mark.asyncio
async def test_admin_force_release_success(service, mock_repo):
    lock_id = str(uuid4())
    ticket = Ticket(
        id=10,
        event_id=1,
        seat_number="A5",
        status=TicketStatus.AVAILABLE,
        lock_id=None,
    )
    mock_repo.force_release_by_lock_id.return_value = ticket

    response = await service.admin_force_release(lock_id)

    assert response.ticket_id == 10
    assert response.seat_number == "A5"
    assert response.event_id == 1
    assert response.previous_status == "RESERVED"
    assert response.current_status == "AVAILABLE"
    mock_repo.force_release_by_lock_id.assert_called_once_with(UUID(lock_id))
    mock_repo.session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_admin_force_release_not_found(service, mock_repo):
    lock_id = str(uuid4())
    mock_repo.force_release_by_lock_id.return_value = None

    with pytest.raises(LockNotFoundError) as exc_info:
        await service.admin_force_release(lock_id)

    assert lock_id in str(exc_info.value)


@pytest.mark.asyncio
async def test_admin_force_release_invalid_uuid(service):
    with pytest.raises(ValueError):
        await service.admin_force_release("not-a-uuid")


@pytest.mark.asyncio
async def test_admin_force_release_operational_error(service, mock_repo):
    lock_id = str(uuid4())
    mock_repo.force_release_by_lock_id.side_effect = DBAPIError(
        "statement", {}, Exception("could not obtain lock")
    )

    with pytest.raises(SeatLockConflictError):
        await service.admin_force_release(lock_id)
