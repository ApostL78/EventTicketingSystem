from app.schemas.ticket_schema import (
    ErrorResponse,
    TicketReserveRequest,
    TicketResponse,
)


def test_ticket_reserve_request_docs():
    """Verify TicketReserveRequest has documentation metadata"""
    schema = TicketReserveRequest.model_json_schema()
    props = schema.get("properties", {})

    # Check ticket_id
    ticket_id = props.get("ticket_id", {})
    assert "description" in ticket_id, "ticket_id missing description"
    assert "examples" in ticket_id or "example" in ticket_id, "ticket_id missing example"


def test_ticket_response_docs():
    """Verify TicketResponse has documentation metadata"""
    schema = TicketResponse.model_json_schema()
    props = schema.get("properties", {})

    # Check status
    status = props.get("status", {})
    assert "description" in status, "status missing description"
    # Check ticket_id
    ticket_id = props.get("ticket_id", {})
    assert "description" in ticket_id, "ticket_id missing description"


def test_error_response_docs():
    """Verify ErrorResponse has documentation metadata"""
    schema = ErrorResponse.model_json_schema()
    props = schema.get("properties", {})

    # Check detail
    detail = props.get("detail", {})
    assert "description" in detail, "detail missing description"
