from datetime import datetime

import pytest
from pydantic import ValidationError


# Expecting import error initially
try:
    from app.schemas.ticket_schema import TicketReserveRequest, TicketResponse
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
