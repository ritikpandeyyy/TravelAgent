"""create trips table

Revision ID: 002_trips
Revises: 001_users
Create Date: 2026-07-01

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "002_trips"
down_revision: Union[str, None] = "001_users"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enum types explicitly; ignore if they already exist
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE tripstatus AS ENUM ('draft','planning','confirmed','completed','cancelled');
        EXCEPTION WHEN duplicate_object THEN null;
        END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE travelstyle AS ENUM ('adventure','luxury','budget','cultural','family','romantic','business','backpacker');
        EXCEPTION WHEN duplicate_object THEN null;
        END $$;
    """)

    op.create_table(
        "trips",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("destination", sa.String(255), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("duration_days", sa.Integer(), nullable=True),
        sa.Column("budget_total", sa.Numeric(12, 2), nullable=True),
        sa.Column("budget_currency", sa.String(10), nullable=False, server_default="INR"),
        # Use sa.Text() + server-side cast — avoids SQLAlchemy auto-creating the type
        sa.Column("travel_style", sa.Text(), nullable=True),
        sa.Column("group_size", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("interests", postgresql.JSON(), nullable=False, server_default="[]"),
        sa.Column("food_preferences", postgresql.JSON(), nullable=False, server_default="[]"),
        sa.Column("accessibility_needs", sa.Text(), nullable=True),
        sa.Column("preferred_transport", sa.String(100), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default="draft"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("cover_image_url", sa.String(500), nullable=True),
        sa.Column("is_public", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_trips_user_id", "trips", ["user_id"])
    op.create_index("ix_trips_status", "trips", ["status"])

    # Apply enum types — must drop default before casting, then restore it
    op.execute("ALTER TABLE trips ALTER COLUMN travel_style TYPE travelstyle USING travel_style::travelstyle")
    op.execute("ALTER TABLE trips ALTER COLUMN status DROP DEFAULT")
    op.execute("ALTER TABLE trips ALTER COLUMN status TYPE tripstatus USING status::tripstatus")
    op.execute("ALTER TABLE trips ALTER COLUMN status SET DEFAULT 'draft'::tripstatus")


def downgrade() -> None:
    op.drop_index("ix_trips_status", table_name="trips")
    op.drop_index("ix_trips_user_id", table_name="trips")
    op.drop_table("trips")
    op.execute("DROP TYPE IF EXISTS tripstatus")
    op.execute("DROP TYPE IF EXISTS travelstyle")
