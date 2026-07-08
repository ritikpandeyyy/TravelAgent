import uuid
from datetime import date, datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean, Date, DateTime, Enum, ForeignKey,
    Integer, Numeric, String, Text, text,
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import TravelStyle, TripStatus

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.itinerary import Itinerary
    from app.models.hotel import Hotel
    from app.models.flight import Flight
    from app.models.budget import Budget
    from app.models.chat_history import ChatHistory


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True,
        default=uuid.uuid4, server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True,
    )

    # Core trip info
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    destination: Mapped[str] = mapped_column(String(255), nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Budget
    budget_total: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    budget_currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR", server_default="INR")

    # Preferences
    travel_style: Mapped[TravelStyle | None] = mapped_column(
        Enum(TravelStyle, name="travelstyle", create_type=False, native_enum=False, values_callable=lambda e: [m.value for m in e]), nullable=True,
    )
    group_size: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    interests: Mapped[list] = mapped_column(JSON, nullable=False, default=list, server_default="[]")
    food_preferences: Mapped[list] = mapped_column(JSON, nullable=False, default=list, server_default="[]")
    accessibility_needs: Mapped[str | None] = mapped_column(Text, nullable=True)
    preferred_transport: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Status & meta
    status: Mapped[TripStatus] = mapped_column(
        Enum(TripStatus, name="tripstatus", create_type=False, native_enum=False, values_callable=lambda e: [m.value for m in e]),
        nullable=False, default=TripStatus.DRAFT, server_default="draft",
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    cover_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_public: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false"),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc), server_default=text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="trips")
    itineraries: Mapped[list["Itinerary"]] = relationship(
        "Itinerary", back_populates="trip", cascade="all, delete-orphan", order_by="Itinerary.day_number",
    )
    hotels: Mapped[list["Hotel"]] = relationship(
        "Hotel", back_populates="trip", cascade="all, delete-orphan",
    )
    flights: Mapped[list["Flight"]] = relationship(
        "Flight", back_populates="trip", cascade="all, delete-orphan",
    )
    budget: Mapped["Budget | None"] = relationship(
        "Budget", back_populates="trip", cascade="all, delete-orphan", uselist=False,
    )
    chat_history: Mapped[list["ChatHistory"]] = relationship(
        "ChatHistory", back_populates="trip", cascade="all, delete-orphan",
    )
