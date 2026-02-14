import re
from collections.abc import AsyncGenerator
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.security import hash_password
from app.main import app
from app.models.admin_user import AdminUser
from app.models.event import Event
from app.models.ticket import Ticket, TicketStatus


def _extract_testid_value(html: str, testid: str) -> str:
    """Extract the text content of an element with the given data-testid."""
    pattern = rf'data-testid="{testid}"[^>]*>([^<]*)<'
    match = re.search(pattern, html)
    return match.group(1).strip() if match else ""


async def _seed_admin(engine: AsyncEngine) -> AdminUser:
    maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as session:
        user = AdminUser(
            username="dashadmin",
            hashed_password=hash_password("dashpass123"),
            is_active=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def dash_admin(app_tables: AsyncEngine) -> AdminUser:
    return await _seed_admin(app_tables)


async def _login(client: AsyncClient) -> dict:
    resp = await client.post(
        "/admin/login",
        data={"username": "dashadmin", "password": "dashpass123"},
        follow_redirects=False,
    )
    return dict(resp.cookies)


class TestDashboardZeroState:
    """Dashboard renders without errors when no events or tickets exist."""

    async def test_dashboard_loads_with_zero_data(
        self, client: AsyncClient, dash_admin: AdminUser  # noqa: ARG002
    ) -> None:
        cookies = await _login(client)
        resp = await client.get("/admin/", cookies=cookies, follow_redirects=True)
        assert resp.status_code == 200

    async def test_dashboard_shows_zero_counts(
        self, client: AsyncClient, dash_admin: AdminUser  # noqa: ARG002
    ) -> None:
        cookies = await _login(client)
        resp = await client.get("/admin/", cookies=cookies, follow_redirects=True)
        text = resp.text
        assert "Total Events" in text
        assert "Total Tickets" in text
        assert _extract_testid_value(text, "total-events") == "0"
        assert _extract_testid_value(text, "total-tickets") == "0"
        assert _extract_testid_value(text, "status-available") == "0"
        assert _extract_testid_value(text, "status-reserved") == "0"
        assert _extract_testid_value(text, "status-sold") == "0"


class TestDashboardWithData:
    """Dashboard shows aggregate counts and recent events."""

    @pytest_asyncio.fixture
    async def seeded_data(self, app_tables: AsyncEngine) -> None:
        maker = async_sessionmaker(
            bind=app_tables, class_=AsyncSession, expire_on_commit=False
        )
        async with maker() as session:
            event = Event(
                name="Concert Alpha",
                date=datetime(2026, 7, 1, 20, 0, tzinfo=UTC),
                venue="Stadium A",
            )
            session.add(event)
            await session.flush()

            tickets = [
                Ticket(
                    event_id=event.id, seat_number="A1", status=TicketStatus.AVAILABLE
                ),
                Ticket(
                    event_id=event.id, seat_number="A2", status=TicketStatus.AVAILABLE
                ),
                Ticket(event_id=event.id, seat_number="B1", status=TicketStatus.RESERVED),
                Ticket(event_id=event.id, seat_number="C1", status=TicketStatus.SOLD),
            ]
            session.add_all(tickets)
            await session.commit()

    async def test_dashboard_shows_correct_aggregate_counts(
        self,
        client: AsyncClient,
        dash_admin: AdminUser,  # noqa: ARG002
        seeded_data: None,  # noqa: ARG002
    ) -> None:
        cookies = await _login(client)
        resp = await client.get("/admin/", cookies=cookies, follow_redirects=True)
        text = resp.text
        assert resp.status_code == 200
        assert _extract_testid_value(text, "total-events") == "1"
        assert _extract_testid_value(text, "total-tickets") == "4"

    async def test_dashboard_shows_per_status_breakdown(
        self,
        client: AsyncClient,
        dash_admin: AdminUser,  # noqa: ARG002
        seeded_data: None,  # noqa: ARG002
    ) -> None:
        cookies = await _login(client)
        resp = await client.get("/admin/", cookies=cookies, follow_redirects=True)
        text = resp.text
        assert _extract_testid_value(text, "status-available") == "2"
        assert _extract_testid_value(text, "status-reserved") == "1"
        assert _extract_testid_value(text, "status-sold") == "1"

    async def test_dashboard_shows_recent_events(
        self,
        client: AsyncClient,
        dash_admin: AdminUser,  # noqa: ARG002
        seeded_data: None,  # noqa: ARG002
    ) -> None:
        cookies = await _login(client)
        resp = await client.get("/admin/", cookies=cookies, follow_redirects=True)
        text = resp.text
        assert "Concert Alpha" in text
        assert "Stadium A" in text
        assert 'data-testid="recent-events"' in text


class TestDashboardRequiresAuth:
    """Dashboard is protected by authentication."""

    @pytest.mark.usefixtures("app_tables")
    async def test_dashboard_redirects_unauthenticated(self, client: AsyncClient) -> None:
        resp = await client.get("/admin/", follow_redirects=False)
        assert resp.status_code in (301, 302, 303, 307)
        assert "/admin/login" in resp.headers.get("location", "")
