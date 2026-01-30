from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from app.core.exceptions import EventNotFoundError
from app.models.event import Event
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
