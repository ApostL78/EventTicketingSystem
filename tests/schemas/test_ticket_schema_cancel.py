import pytest
from pydantic import ValidationError

from app.schemas.ticket_schema import TicketCancelRequest


def test_ticket_cancel_request_valid():
    """Test creating a valid TicketCancelRequest."""
    lock_id = "550e8400-e29b-41d4-a716-446655440000"
    request = TicketCancelRequest(lock_id=lock_id)
    assert request.lock_id == lock_id


def test_ticket_cancel_request_missing_lock_id():
    """Test that lock_id is required."""
    with pytest.raises(ValidationError):
        TicketCancelRequest()
