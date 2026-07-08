import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import FlightClass

if TYPE_CHECKING:
    from app.models.trip import Trip


class Flight(Base):
    __tablename__ = "flights"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True,
        default=uuid.uuid4, server_default=text("gen_random_uuid()"),
    )
    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    airline: Mapped[str | None] = mapped_column(String(100), nullable=True)
    flight_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    from_airport: Mapped[str] = mapped_column(String(10), nullable=False)
    to_airport: Mapped[str] = mapped_column(String(10), nullable=False)
    departure_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    arrival_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    price: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    flight_class: Mapped[FlightClass] = mapped_column(
        Enum(FlightClass, name="flightclass", create_type=False, native_enum=False, values_callable=lambda e: [m.value for m in e]),
        nullable=False, default=FlightClass.ECONOMY, server_default="economy",
    )
    layovers: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    is_selected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc), server_default=text("now()"),
    )

    trip: Mapped["Trip"] = relationship("Trip", back_populates="flights")
