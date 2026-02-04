from datetime import datetime, timezone

import pytest

from app.models.ticket import Ticket, TicketStatus
from app.repositories.event_repository import EventRepository


@pytest.mark.asyncio
async def test_create_event(db_session):
    repo = EventRepository(db_session)

    event = await repo.create(
        name="Rock Concert",
        date=datetime(2026, 6, 15, 20, 0, tzinfo=timezone.utc),
        venue="Main Arena",
    )

    assert event.id is not None
    assert event.name == "Rock Concert"
    assert event.venue == "Main Arena"
    assert event.created_at is not None


@pytest.mark.asyncio
async def test_get_by_id(db_session):
    repo = EventRepository(db_session)

    event = await repo.create(
        name="Jazz Night",
        date=datetime(2026, 7, 1, 19, 0, tzinfo=timezone.utc),
        venue="Jazz Club",
    )

    fetched = await repo.get_by_id(event.id)
    assert fetched is not None
    assert fetched.id == event.id
    assert fetched.name == "Jazz Night"


@pytest.mark.asyncio
async def test_get_by_id_not_found(db_session):
    repo = EventRepository(db_session)

    fetched = await repo.get_by_id(99999)
    assert fetched is None


@pytest.mark.asyncio
async def test_get_all(db_session):
    repo = EventRepository(db_session)

    await repo.create(
        name="Event 1",
        date=datetime(2026, 8, 1, 18, 0, tzinfo=timezone.utc),
        venue="Venue 1",
    )
    await repo.create(
        name="Event 2",
        date=datetime(2026, 8, 2, 18, 0, tzinfo=timezone.utc),
        venue="Venue 2",
    )

    events = await repo.get_all(skip=0, limit=10)
    assert len(events) == 2


@pytest.mark.asyncio
async def test_get_all_pagination(db_session):
    repo = EventRepository(db_session)

    for i in range(5):
        await repo.create(
            name=f"Event {i}",
            date=datetime(2026, 9, i + 1, 18, 0, tzinfo=timezone.utc),
            venue=f"Venue {i}",
        )

    page1 = await repo.get_all(skip=0, limit=2)
    assert len(page1) == 2

    page2 = await repo.get_all(skip=2, limit=2)
    assert len(page2) == 2

    page3 = await repo.get_all(skip=4, limit=2)
    assert len(page3) == 1


@pytest.mark.asyncio
async def test_count(db_session):
    repo = EventRepository(db_session)

    assert await repo.count() == 0

    await repo.create(
        name="Event 1",
        date=datetime(2026, 10, 1, 18, 0, tzinfo=timezone.utc),
        venue="Venue 1",
    )
    assert await repo.count() == 1


@pytest.mark.asyncio
async def test_get_tickets_for_event(db_session):
    repo = EventRepository(db_session)
    event = await repo.create(
        name="Concert",
        date=datetime(2026, 11, 1, 20, 0, tzinfo=timezone.utc),
        venue="Arena",
    )

    tickets = [
        Ticket(event_id=event.id, seat_number="A1", status=TicketStatus.AVAILABLE),
        Ticket(event_id=event.id, seat_number="A2", status=TicketStatus.RESERVED),
        Ticket(event_id=event.id, seat_number="A3", status=TicketStatus.SOLD),
    ]
    db_session.add_all(tickets)
    await db_session.flush()

    result = await repo.get_tickets_for_event(event.id)
    assert len(result) == 3
    seat_numbers = [t.seat_number for t in result]
    assert seat_numbers == ["A1", "A2", "A3"]  # ordered by seat_number


@pytest.mark.asyncio
async def test_get_tickets_for_event_with_status_filter(db_session):
    repo = EventRepository(db_session)
    event = await repo.create(
        name="Concert",
        date=datetime(2026, 11, 1, 20, 0, tzinfo=timezone.utc),
        venue="Arena",
    )

    tickets = [
        Ticket(event_id=event.id, seat_number="A1", status=TicketStatus.AVAILABLE),
        Ticket(event_id=event.id, seat_number="A2", status=TicketStatus.RESERVED),
        Ticket(event_id=event.id, seat_number="A3", status=TicketStatus.SOLD),
    ]
    db_session.add_all(tickets)
    await db_session.flush()

    result = await repo.get_tickets_for_event(event.id, status=TicketStatus.RESERVED)
    assert len(result) == 1
    assert result[0].seat_number == "A2"
    assert result[0].status == TicketStatus.RESERVED


@pytest.mark.asyncio
async def test_get_tickets_for_event_empty(db_session):
    repo = EventRepository(db_session)
    event = await repo.create(
        name="Empty Event",
        date=datetime(2026, 11, 1, 20, 0, tzinfo=timezone.utc),
        venue="Arena",
    )

    result = await repo.get_tickets_for_event(event.id)
    assert result == []


@pytest.mark.asyncio
async def test_get_seat_counts_by_status(db_session):
    repo = EventRepository(db_session)
    event = await repo.create(
        name="Concert",
        date=datetime(2026, 11, 1, 20, 0, tzinfo=timezone.utc),
        venue="Arena",
    )

    tickets = [
        Ticket(event_id=event.id, seat_number="A1", status=TicketStatus.AVAILABLE),
        Ticket(event_id=event.id, seat_number="A2", status=TicketStatus.AVAILABLE),
        Ticket(event_id=event.id, seat_number="A3", status=TicketStatus.RESERVED),
        Ticket(event_id=event.id, seat_number="A4", status=TicketStatus.SOLD),
    ]
    db_session.add_all(tickets)
    await db_session.flush()

    counts = await repo.get_seat_counts_by_status(event.id)
    assert counts.get("AVAILABLE") == 2
    assert counts.get("RESERVED") == 1
    assert counts.get("SOLD") == 1
