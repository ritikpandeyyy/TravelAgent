import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import ActivityCategory, TimeOfDay

if TYPE_CHECKING:
    from app.models.itinerary import Itinerary


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True,
        default=uuid.uuid4, server_default=text("gen_random_uuid()"),
    )
    itinerary_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("itineraries.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    time_of_day: Mapped[TimeOfDay | None] = mapped_column(
        Enum(TimeOfDay, name="timeofday", create_type=False, native_enum=False, values_callable=lambda e: [m.value for m in e]), nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_cost: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    category: Mapped[ActivityCategory] = mapped_column(
        Enum(ActivityCategory, name="activitycategory", create_type=False, native_enum=False, values_callable=lambda e: [m.value for m in e]),
        nullable=False, default=ActivityCategory.OTHER, server_default="other",
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc), server_default=text("now()"),
    )

    itinerary: Mapped["Itinerary"] = relationship("Itinerary", back_populates="activities")
