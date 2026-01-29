"""create_events_table

Revision ID: b5f1c2d3e4a6
Revises: a3ef8aa064b8
Create Date: 2026-02-11 12:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b5f1c2d3e4a6"
down_revision: str | Sequence[str] | None = "a3ef8aa064b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Create events table
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("venue", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_events_id"), "events", ["id"], unique=False)

    # Add foreign key constraint on tickets.event_id -> events.id
    op.create_foreign_key(
        "fk_tickets_event_id_events",
        "tickets",
        "events",
        ["event_id"],
        ["id"],
    )

    # Add unique constraint on (event_id, seat_number)
    op.create_unique_constraint(
        "uq_ticket_event_seat",
        "tickets",
        ["event_id", "seat_number"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_ticket_event_seat", "tickets", type_="unique")
    op.drop_constraint("fk_tickets_event_id_events", "tickets", type_="foreignkey")
    op.drop_index(op.f("ix_events_id"), table_name="events")
    op.drop_table("events")
