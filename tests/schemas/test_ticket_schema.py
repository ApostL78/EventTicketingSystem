from datetime import datetime

import pytest
from pydantic import ValidationError


try:
    from app.schemas.ticket_schema import BookingConfirmation  # New
    from app.schemas.ticket_schema import BookingResponse  # New
    from app.schemas.ticket_schema import (
        TicketReserveRequest,
        TicketResponse,
    )
except ImportError:
    pass


def test_ticket_reserve_request_schema():
    """Test TicketReserveRequest schema validation"""
    # Valid
    req = TicketReserveRequest(ticket_id=1)
    assert req.ticket_id == 1

    # Invalid (missing field) - assuming ticket_id is required
    with pytest.raises(ValidationError):
        TicketReserveRequest()


def test_ticket_response_schema():
    """Test TicketResponse schema structure"""
    now = datetime.now()
    resp = TicketResponse(id=1, ticket_id=100, status="RESERVED", lock_expires_at=now)
    assert resp.id == 1
    assert resp.ticket_id == 100
    assert resp.status == "RESERVED"
    assert resp.lock_expires_at == now


def test_booking_confirmation_schema():
    """Test BookingConfirmation schema"""
    # Valid
    req = BookingConfirmation(lock_id="lock123", payment_token="pay_abc")
    assert req.lock_id == "lock123"
    assert req.payment_token == "pay_abc"

    # Missing fields
    with pytest.raises(ValidationError):
        BookingConfirmation(lock_id="lock123")


def test_booking_response_schema():
    """Test BookingResponse schema"""
    resp = BookingResponse(id=1, status="SOLD", seat_number="A1")
    assert resp.id == 1
    assert resp.status == "SOLD"
    assert resp.seat_number == "A1"
