import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import TravelStyle, TripStatus


class TripCreate(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    title: str = Field(min_length=2, max_length=255)
    destination: str = Field(min_length=2, max_length=255)
    start_date: date | None = None
    end_date: date | None = None
    budget_total: float | None = Field(default=None, gt=0)
    budget_currency: str = Field(default="INR", max_length=10)
    travel_style: TravelStyle | None = None
    group_size: int = Field(default=1, ge=1, le=50)
    interests: list[str] = Field(default_factory=list)
    food_preferences: list[str] = Field(default_factory=list)
    accessibility_needs: str | None = None
    preferred_transport: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "TripCreate":
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class TripUpdate(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    title: str | None = Field(default=None, min_length=2, max_length=255)
    destination: str | None = Field(default=None, min_length=2, max_length=255)
    start_date: date | None = None
    end_date: date | None = None
    budget_total: float | None = Field(default=None, gt=0)
    budget_currency: str | None = Field(default=None, max_length=10)
    travel_style: TravelStyle | None = None
    group_size: int | None = Field(default=None, ge=1, le=50)
    interests: list[str] | None = None
    food_preferences: list[str] | None = None
    accessibility_needs: str | None = None
    preferred_transport: str | None = None
    status: TripStatus | None = None
    notes: str | None = None
    is_public: bool | None = None


class TripResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    destination: str
    start_date: date | None
    end_date: date | None
    duration_days: int | None
    budget_total: float | None
    budget_currency: str
    travel_style: TravelStyle | None
    group_size: int
    interests: list[Any]
    food_preferences: list[Any]
    accessibility_needs: str | None
    preferred_transport: str | None
    status: TripStatus
    notes: str | None
    cover_image_url: str | None
    is_public: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TripListResponse(BaseModel):
    items: list[TripResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
