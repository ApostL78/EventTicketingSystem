from sqladmin import ModelView

from app.models.event import Event


class EventAdmin(ModelView, model=Event):
    column_list = [Event.id, Event.name, Event.date, Event.venue, Event.created_at]
    column_searchable_list = [Event.name, Event.venue]
    column_sortable_list = [Event.id, Event.name, Event.date, Event.created_at]
    column_filters = [Event.date]

    can_create = True
    can_edit = True
    can_delete = False
    can_export = True

    category = "Events"
    icon = "fa-solid fa-calendar"

    page_size = 25
    page_size_options = [25, 50, 100]

    form_excluded_columns = [Event.tickets]
