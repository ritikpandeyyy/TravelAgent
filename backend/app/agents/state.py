from __future__ import annotations

from typing import Any, TypedDict


class TripPlanState(TypedDict):
    # ── User input ──────────────────────────────────────────────────────────
    user_request: str
    user_id: str
    trip_id: str | None

    # ── Parsed trip parameters (filled by planner agent) ────────────────────
    destination: str
    duration_days: int
    budget_inr: float
    travel_style: str
    group_size: int
    interests: list[str]
    food_preferences: list[str]
    start_date: str | None
    nationality: str

    # ── Specialist agent outputs ─────────────────────────────────────────────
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

    # ── Final merged output ──────────────────────────────────────────────────
    itinerary: dict[str, Any]

    # ── Execution tracking ───────────────────────────────────────────────────
    steps_completed: list[str]
    error: str | None
