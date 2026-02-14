from sqladmin import ModelView
from sqladmin.filters import StaticValuesFilter

from app.models.ticket import Ticket, TicketStatus


class TicketAdmin(ModelView, model=Ticket):
    column_list = [
        Ticket.id,
        Ticket.event_id,
        Ticket.seat_number,
        Ticket.status,
        Ticket.lock_id,
        Ticket.created_at,
    ]
    column_searchable_list = [Ticket.seat_number, Ticket.lock_id]
    column_sortable_list = [Ticket.id, Ticket.status, Ticket.created_at, Ticket.event_id]
    column_filters = [
        StaticValuesFilter(
            column=Ticket.status,
            values=[(s.value, s.value) for s in TicketStatus],
            title="Status",
        ),
    ]

    can_create = False
    can_edit = True
    can_delete = False
    can_export = True

    category = "Tickets"
    icon = "fa-solid fa-ticket"

    page_size = 25
    page_size_options = [25, 50, 100]
