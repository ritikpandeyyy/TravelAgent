"""create supporting tables (itineraries, activities, hotels, flights, budgets, chat_history)

Revision ID: 003_supporting
Revises: 002_trips
Create Date: 2026-07-01

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "003_supporting"
down_revision: Union[str, None] = "002_trips"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enum types explicitly; use Text() in create_table to avoid
    # SQLAlchemy's _on_table_create auto-create event firing again.
    op.execute("CREATE TYPE timeofday AS ENUM ('morning','afternoon','evening','night')")
    op.execute("CREATE TYPE activitycategory AS ENUM ('food','sightseeing','transport','activity','accommodation','shopping','other')")
    op.execute("CREATE TYPE flightclass AS ENUM ('economy','premium_economy','business','first')")
    op.execute("CREATE TYPE messagerole AS ENUM ('user','assistant','system')")

    # itineraries
    op.create_table(
        "itineraries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day_number", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_itineraries_trip_id", "itineraries", ["trip_id"])

    # activities — use Text() for enum columns, cast after
    op.create_table(
        "activities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("itinerary_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("itineraries.id", ondelete="CASCADE"), nullable=False),
        sa.Column("time_of_day", sa.Text(), nullable=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("estimated_cost", sa.Numeric(10, 2), nullable=True),
        sa.Column("category", sa.Text(), nullable=False, server_default="other"),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_activities_itinerary_id", "activities", ["itinerary_id"])
    op.execute("ALTER TABLE activities ALTER COLUMN time_of_day TYPE timeofday USING time_of_day::timeofday")
    op.execute("ALTER TABLE activities ALTER COLUMN category DROP DEFAULT")
    op.execute("ALTER TABLE activities ALTER COLUMN category TYPE activitycategory USING category::activitycategory")
    op.execute("ALTER TABLE activities ALTER COLUMN category SET DEFAULT 'other'::activitycategory")

    # hotels
    op.create_table(
        "hotels",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column("check_in", sa.Date(), nullable=True),
        sa.Column("check_out", sa.Date(), nullable=True),
        sa.Column("price_per_night", sa.Numeric(10, 2), nullable=True),
        sa.Column("total_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("rating", sa.Numeric(2, 1), nullable=True),
        sa.Column("amenities", postgresql.JSON(), nullable=False, server_default="[]"),
        sa.Column("booking_url", sa.String(500), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_selected", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_hotels_trip_id", "hotels", ["trip_id"])

    # flights — use Text() for flight_class, cast after
    op.create_table(
        "flights",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False),
        sa.Column("airline", sa.String(100), nullable=True),
        sa.Column("flight_number", sa.String(20), nullable=True),
        sa.Column("from_airport", sa.String(10), nullable=False),
        sa.Column("to_airport", sa.String(10), nullable=False),
        sa.Column("departure_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("arrival_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("price", sa.Numeric(10, 2), nullable=True),
        sa.Column("flight_class", sa.Text(), nullable=False, server_default="economy"),
        sa.Column("layovers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_selected", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_flights_trip_id", "flights", ["trip_id"])
    op.execute("ALTER TABLE flights ALTER COLUMN flight_class DROP DEFAULT")
    op.execute("ALTER TABLE flights ALTER COLUMN flight_class TYPE flightclass USING flight_class::flightclass")
    op.execute("ALTER TABLE flights ALTER COLUMN flight_class SET DEFAULT 'economy'::flightclass")

    # budgets
    op.create_table(
        "budgets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("flights_cost", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("hotels_cost", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("food_cost", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("transport_cost", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("activities_cost", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("shopping_cost", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("emergency_buffer", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("total_cost", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(10), nullable=False, server_default="INR"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_budgets_trip_id", "budgets", ["trip_id"])

    # chat_history — use Text() for role, cast after
    op.create_table(
        "chat_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trips.id", ondelete="SET NULL"), nullable=True),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("meta", postgresql.JSON(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_chat_history_user_id", "chat_history", ["user_id"])
    op.create_index("ix_chat_history_trip_id", "chat_history", ["trip_id"])
    op.execute("ALTER TABLE chat_history ALTER COLUMN role TYPE messagerole USING role::messagerole")


def downgrade() -> None:
    op.drop_table("chat_history")
    op.drop_table("budgets")
    op.drop_table("flights")
    op.drop_table("hotels")
    op.drop_table("activities")
    op.drop_table("itineraries")
    op.execute("DROP TYPE IF EXISTS messagerole")
    op.execute("DROP TYPE IF EXISTS flightclass")
    op.execute("DROP TYPE IF EXISTS activitycategory")
    op.execute("DROP TYPE IF EXISTS timeofday")
