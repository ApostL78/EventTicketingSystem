import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from app.core.exceptions import EventNotFoundError
from app.models.event import Event
from app.models.ticket import Ticket, TicketStatus
from app.schemas.event_schema import EventCreateRequest
from app.services.event_service import EventService


def _make_event(event_id: int = 1, name: str = "Concert", ticket_count: int = 0) -> Event:
    event = Event(
        id=event_id,
        name=name,
        date=datetime(2026, 6, 15, 20, 0, tzinfo=timezone.utc),
        venue="Arena",
        created_at=datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    event.ticket_count = ticket_count
    return event


@pytest.mark.asyncio
async def test_create_event_success():
    mock_event_repo = AsyncMock()
    mock_ticket_repo = AsyncMock()

    created_event = _make_event()
    mock_event_repo.create.return_value = created_event

    service = EventService(mock_event_repo, mock_ticket_repo)
    request = EventCreateRequest(
        name="Concert",
        date=datetime(2026, 6, 15, 20, 0, tzinfo=timezone.utc),
        venue="Arena",
        seats=["A1", "A2", "A3"],
    )

    result = await service.create_event(request)

    assert result.id == 1
    assert result.name == "Concert"
    assert result.total_seats == 3
    mock_event_repo.create.assert_called_once_with(
        name="Concert",
        date=datetime(2026, 6, 15, 20, 0, tzinfo=timezone.utc),
        venue="Arena",
    )
    mock_ticket_repo.bulk_create.assert_called_once_with(
        event_id=1, seat_numbers=["A1", "A2", "A3"]
    )


@pytest.mark.asyncio
async def test_get_event_success():
    mock_event_repo = AsyncMock()
    mock_ticket_repo = AsyncMock()

    event = _make_event()
    mock_event_repo.get_by_id.return_value = event
    mock_event_repo.get_seat_counts_by_status.return_value = {
        "AVAILABLE": 8,
        "RESERVED": 1,
        "SOLD": 1,
    }

    service = EventService(mock_event_repo, mock_ticket_repo)
    result = await service.get_event(1)

    assert result.id == 1
    assert result.total_seats == 10
    assert result.seat_counts.available == 8
    assert result.seat_counts.reserved == 1
    assert result.seat_counts.sold == 1


@pytest.mark.asyncio
async def test_get_event_not_found():
    mock_event_repo = AsyncMock()
    mock_ticket_repo = AsyncMock()
    mock_event_repo.get_by_id.return_value = None

    service = EventService(mock_event_repo, mock_ticket_repo)

    with pytest.raises(EventNotFoundError):
        await service.get_event(999)


@pytest.mark.asyncio
async def test_list_events():
    mock_event_repo = AsyncMock()
    mock_ticket_repo = AsyncMock()

    events = [
        _make_event(event_id=1, name="Event 1", ticket_count=3),
        _make_event(event_id=2, name="Event 2", ticket_count=2),
    ]
    mock_event_repo.get_all_with_ticket_counts.return_value = events
    mock_event_repo.count.return_value = 2

    service = EventService(mock_event_repo, mock_ticket_repo)
    result = await service.list_events(skip=0, limit=20)

    assert result.total == 2
    assert len(result.items) == 2
    assert result.items[0].total_seats == 3
    assert result.items[1].total_seats == 2


def _make_ticket(
    seat_number: str = "A1",
    ticket_status: TicketStatus = TicketStatus.AVAILABLE,
    lock_id: uuid.UUID | None = None,
    lock_expires_at: datetime | None = None,
) -> Ticket:
    t = Ticket()
    t.seat_number = seat_number
    t.status = ticket_status
    t.lock_id = lock_id
    t.lock_expires_at = lock_expires_at
    return t


@pytest.mark.asyncio
async def test_get_event_stats_mixed_statuses():
    mock_event_repo = AsyncMock()
    mock_ticket_repo = AsyncMock()

    event = _make_event()
    mock_event_repo.get_by_id.return_value = event
    mock_event_repo.get_seat_counts_by_status.return_value = {
        "AVAILABLE": 2,
        "RESERVED": 1,
        "SOLD": 1,
    }

    lock_uuid = uuid.uuid4()
    lock_exp = datetime(2026, 6, 15, 21, 0, tzinfo=timezone.utc)
    mock_event_repo.get_tickets_for_event.return_value = [
        _make_ticket("A1", TicketStatus.AVAILABLE),
        _make_ticket("A2", TicketStatus.AVAILABLE),
        _make_ticket(
            "A3", TicketStatus.RESERVED, lock_id=lock_uuid, lock_expires_at=lock_exp
        ),
        _make_ticket("A4", TicketStatus.SOLD),
    ]

    service = EventService(mock_event_repo, mock_ticket_repo)
    result = await service.get_event_stats(1)

    assert result.event_id == 1
    assert result.event_name == "Concert"
    assert result.total_seats == 4
    assert result.seat_counts.available == 2
    assert result.seat_counts.reserved == 1
    assert result.seat_counts.sold == 1
    assert len(result.seats) == 4
    # Check reserved seat has lock details
    reserved = [s for s in result.seats if s.status == "RESERVED"][0]
    assert reserved.lock_id == str(lock_uuid)
    assert reserved.lock_expires_at == lock_exp


@pytest.mark.asyncio
async def test_get_event_stats_with_status_filter():
    mock_event_repo = AsyncMock()
    mock_ticket_repo = AsyncMock()

    event = _make_event()
    mock_event_repo.get_by_id.return_value = event
    mock_event_repo.get_seat_counts_by_status.return_value = {
        "AVAILABLE": 2,
        "RESERVED": 1,
        "SOLD": 1,
    }
    mock_event_repo.get_tickets_for_event.return_value = [
        _make_ticket("A3", TicketStatus.RESERVED),
    ]

    service = EventService(mock_event_repo, mock_ticket_repo)
    result = await service.get_event_stats(1, status_filter=TicketStatus.RESERVED)

    # Counts still reflect ALL seats
    assert result.total_seats == 4
    assert result.seat_counts.available == 2
    # But seats list is filtered
    assert len(result.seats) == 1
    assert result.seats[0].status == "RESERVED"
    mock_event_repo.get_tickets_for_event.assert_called_once_with(
        1, status=TicketStatus.RESERVED
    )


@pytest.mark.asyncio
async def test_get_event_stats_not_found():
    mock_event_repo = AsyncMock()
    mock_ticket_repo = AsyncMock()
    mock_event_repo.get_by_id.return_value = None

    service = EventService(mock_event_repo, mock_ticket_repo)

    with pytest.raises(EventNotFoundError):
        await service.get_event_stats(999)


@pytest.mark.asyncio
async def test_get_event_stats_empty_event():
    mock_event_repo = AsyncMock()
    mock_ticket_repo = AsyncMock()

    event = _make_event()
    mock_event_repo.get_by_id.return_value = event
    mock_event_repo.get_seat_counts_by_status.return_value = {}
    mock_event_repo.get_tickets_for_event.return_value = []

    service = EventService(mock_event_repo, mock_ticket_repo)
    result = await service.get_event_stats(1)

    assert result.total_seats == 0
    assert result.seat_counts.available == 0
    assert result.seat_counts.reserved == 0
    assert result.seat_counts.sold == 0
    assert result.seats == []
