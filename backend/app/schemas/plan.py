from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class PlanRequest(BaseModel):
    message: str = Field(
        min_length=10,
        description="Natural language trip request",
        examples=["I want a 7-day trip to Japan in October with a budget of ₹2 lakh. I love anime, hiking, and photography."],
    )
    trip_id: str | None = Field(
        default=None,
        description="Attach plan to existing trip (optional)",
    )


class AgentProgress(BaseModel):
    agent: str
    status: str  # pending | running | done | error


class PlanResponse(BaseModel):
    trip_id: str | None
    destination: str
    duration_days: int
    budget_inr: float
    destination_info: dict[str, Any]
    weather_info: dict[str, Any]
    flight_options: list[dict[str, Any]]
    hotel_options: list[dict[str, Any]]
    activities: list[dict[str, Any]]
    restaurants: list[dict[str, Any]]
    budget_breakdown: dict[str, Any]
    visa_info: dict[str, Any]
    packing_list: list[str]
    local_guide: dict[str, Any]
    itinerary: dict[str, Any]
    agents_completed: list[str]


class ChatMessage(BaseModel):
    role: str  # user | assistant
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    trip_id: str | None = None


class ChatResponse(BaseModel):
    reply: str
    trip_id: str | None
