"""
Orchestrates the multi-agent pipeline for a trip plan request.
"""
from __future__ import annotations

import structlog
from fastapi import HTTPException, status

import redis.asyncio as aioredis

from app.agents.memory import load_history, save_message
from app.schemas.plan import PlanRequest, PlanResponse

logger = structlog.get_logger(__name__)

# Ordered list of agent steps (for progress tracking)
AGENT_STEPS = [
    "planner", "destination", "weather", "flight", "hotel",
    "activity", "restaurant", "budget", "visa", "packing",
    "local_guide", "itinerary",
]


class PlannerService:
    def __init__(self, redis: aioredis.Redis) -> None:
        self._redis = redis

    async def plan_trip(
        self,
        request: PlanRequest,
        user_id: str,
    ) -> PlanResponse:
        logger.info("plan_trip_started", user_id=user_id, trip_id=request.trip_id)

        # Save user message to memory
        await save_message(self._redis, user_id, request.trip_id, "user", request.message)

        try:
            from app.agents.graph import get_graph
        except RuntimeError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(e),
            )

        # Build initial state
        initial_state = {
            "user_request": request.message,
            "user_id": user_id,
            "trip_id": request.trip_id,
            "destination": "",
            "duration_days": 7,
            "budget_inr": 100_000.0,
            "travel_style": "leisure",
            "group_size": 1,
            "interests": [],
            "food_preferences": [],
            "start_date": None,
            "nationality": "Indian",
            "destination_info": {},
            "weather_info": {},
            "flight_options": [],
            "hotel_options": [],
            "activities": [],
            "restaurants": [],
            "budget_breakdown": {},
            "visa_info": {},
            "packing_list": [],
            "local_guide": {},
            "itinerary": {},
            "steps_completed": [],
            "error": None,
        }

        graph = get_graph()
        try:
            final_state = await graph.ainvoke(initial_state)
        except Exception as e:
            logger.error("plan_trip_failed", user_id=user_id, error=str(e))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Planning failed: {str(e)}",
            )

        # Save assistant response summary to memory
        summary = f"Created travel plan for {final_state.get('destination')} — {final_state.get('duration_days')} days"
        await save_message(self._redis, user_id, request.trip_id, "assistant", summary)

        logger.info(
            "plan_trip_completed",
            user_id=user_id,
            destination=final_state.get("destination"),
            steps=final_state.get("steps_completed"),
        )

        return PlanResponse(
            trip_id=request.trip_id,
            destination=final_state.get("destination", ""),
            duration_days=final_state.get("duration_days", 7),
            budget_inr=final_state.get("budget_inr", 0),
            destination_info=final_state.get("destination_info", {}),
            weather_info=final_state.get("weather_info", {}),
            flight_options=final_state.get("flight_options", []),
            hotel_options=final_state.get("hotel_options", []),
            activities=final_state.get("activities", []),
            restaurants=final_state.get("restaurants", []),
            budget_breakdown=final_state.get("budget_breakdown", {}),
            visa_info=final_state.get("visa_info", {}),
            packing_list=final_state.get("packing_list", []),
            local_guide=final_state.get("local_guide", {}),
            itinerary=final_state.get("itinerary", {}),
            agents_completed=final_state.get("steps_completed", []),
        )

    async def get_history(self, user_id: str, trip_id: str | None) -> list[dict]:
        return await load_history(self._redis, user_id, trip_id)
