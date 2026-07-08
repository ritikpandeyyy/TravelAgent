"""
LangGraph node functions — one per specialist agent.
Each node receives the full TripPlanState, calls the LLM, and returns a state patch.
"""
from __future__ import annotations

import structlog

from app.agents.base import call_agent
from app.agents.state import TripPlanState
from app.prompts.agents import (
    PLANNER_SYSTEM,
    DESTINATION_SYSTEM,
    WEATHER_SYSTEM,
    FLIGHT_SYSTEM,
    HOTEL_SYSTEM,
    BUDGET_SYSTEM,
    ACTIVITY_SYSTEM,
    RESTAURANT_SYSTEM,
    VISA_SYSTEM,
    PACKING_SYSTEM,
    LOCAL_GUIDE_SYSTEM,
    ITINERARY_SYSTEM,
)

logger = structlog.get_logger(__name__)


# ── Helper ───────────────────────────────────────────────────────────────────

def _trip_context(state: TripPlanState) -> str:
    return (
        f"Destination: {state.get('destination', 'Unknown')}\n"
        f"Duration: {state.get('duration_days', 7)} days\n"
        f"Budget: ₹{state.get('budget_inr', 0):,.0f} INR (total for group)\n"
        f"Travel style: {state.get('travel_style', 'leisure')}\n"
        f"Group size: {state.get('group_size', 1)} person(s)\n"
        f"Interests: {', '.join(state.get('interests', []))}\n"
        f"Food preferences: {', '.join(state.get('food_preferences', []))}\n"
        f"Start date: {state.get('start_date') or 'flexible'}\n"
        f"Nationality: {state.get('nationality', 'Indian')}"
    )


# ── Node 1: Planner — parse natural language request ─────────────────────────

async def planner_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="planner")
    result = await call_agent(
        system_prompt=PLANNER_SYSTEM,
        user_message=f"User request: {state['user_request']}",
        temperature=0.3,
    )
    steps = list(state.get("steps_completed", []))
    steps.append("planner")
    return {
        "destination": result.get("destination", ""),
        "duration_days": result.get("duration_days", 7),
        "budget_inr": result.get("budget_inr", 50000.0),
        "travel_style": result.get("travel_style", "leisure"),
        "group_size": result.get("group_size", 1),
        "interests": result.get("interests", []),
        "food_preferences": result.get("food_preferences", []),
        "start_date": result.get("start_date"),
        "nationality": result.get("nationality", "Indian"),
        "steps_completed": steps,
    }


# ── Node 2: Destination Agent ─────────────────────────────────────────────────

async def destination_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="destination")
    result = await call_agent(
        system_prompt=DESTINATION_SYSTEM,
        user_message=(
            f"Analyse this destination for a traveler:\n{_trip_context(state)}"
        ),
    )
    steps = list(state.get("steps_completed", []))
    steps.append("destination")
    return {"destination_info": result, "steps_completed": steps}


# ── Node 3: Weather Agent ─────────────────────────────────────────────────────

async def weather_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="weather")
    result = await call_agent(
        system_prompt=WEATHER_SYSTEM,
        user_message=_trip_context(state),
        temperature=0.3,
    )
    steps = list(state.get("steps_completed", []))
    steps.append("weather")
    return {"weather_info": result, "steps_completed": steps}


# ── Node 4: Flight Agent ──────────────────────────────────────────────────────

async def flight_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="flight")
    result = await call_agent(
        system_prompt=FLIGHT_SYSTEM,
        user_message=_trip_context(state),
        temperature=0.5,
    )
    options = result.get("options", [result])
    steps = list(state.get("steps_completed", []))
    steps.append("flight")
    return {"flight_options": options if isinstance(options, list) else [result], "steps_completed": steps}


# ── Node 5: Hotel Agent ───────────────────────────────────────────────────────

async def hotel_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="hotel")
    result = await call_agent(
        system_prompt=HOTEL_SYSTEM,
        user_message=_trip_context(state),
        temperature=0.5,
    )
    recs = result.get("recommendations", [])
    steps = list(state.get("steps_completed", []))
    steps.append("hotel")
    return {"hotel_options": recs if isinstance(recs, list) else [result], "steps_completed": steps}


# ── Node 6: Activity Agent ────────────────────────────────────────────────────

async def activity_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="activity")
    result = await call_agent(
        system_prompt=ACTIVITY_SYSTEM,
        user_message=_trip_context(state),
    )
    activities = result.get("activities", [])
    steps = list(state.get("steps_completed", []))
    steps.append("activity")
    return {"activities": activities if isinstance(activities, list) else [], "steps_completed": steps}


# ── Node 7: Restaurant Agent ──────────────────────────────────────────────────

async def restaurant_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="restaurant")
    result = await call_agent(
        system_prompt=RESTAURANT_SYSTEM,
        user_message=_trip_context(state),
    )
    restaurants = result.get("restaurants", [])
    steps = list(state.get("steps_completed", []))
    steps.append("restaurant")
    return {"restaurants": restaurants if isinstance(restaurants, list) else [], "steps_completed": steps}


# ── Node 8: Budget Agent ──────────────────────────────────────────────────────

async def budget_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="budget")
    context = (
        f"{_trip_context(state)}\n\n"
        f"Flight cost estimate: ₹{sum(f.get('estimated_price_inr', 0) for f in state.get('flight_options', [{}])) / max(len(state.get('flight_options', [{}])), 1):,.0f}\n"
        f"Hotel options: {len(state.get('hotel_options', []))} found"
    )
    result = await call_agent(
        system_prompt=BUDGET_SYSTEM,
        user_message=context,
        temperature=0.3,
    )
    steps = list(state.get("steps_completed", []))
    steps.append("budget")
    return {"budget_breakdown": result, "steps_completed": steps}


# ── Node 9: Visa Agent ────────────────────────────────────────────────────────

async def visa_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="visa")
    result = await call_agent(
        system_prompt=VISA_SYSTEM,
        user_message=f"Visa info for Indian passport to: {state.get('destination')}",
        temperature=0.2,
    )
    steps = list(state.get("steps_completed", []))
    steps.append("visa")
    return {"visa_info": result, "steps_completed": steps}


# ── Node 10: Packing Agent ────────────────────────────────────────────────────

async def packing_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="packing")
    context = (
        f"{_trip_context(state)}\n"
        f"Weather: {state.get('weather_info', {}).get('weather_summary', 'unknown')}\n"
        f"Activities planned: {', '.join(a.get('title','') for a in state.get('activities', [])[:5])}"
    )
    result = await call_agent(
        system_prompt=PACKING_SYSTEM,
        user_message=context,
        temperature=0.4,
    )
    all_items = (
        result.get("essentials", [])
        + result.get("clothing", [])
        + result.get("documents", [])
        + result.get("electronics", [])
    )
    steps = list(state.get("steps_completed", []))
    steps.append("packing")
    return {"packing_list": all_items, "steps_completed": steps}


# ── Node 11: Local Guide Agent ────────────────────────────────────────────────

async def local_guide_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="local_guide")
    result = await call_agent(
        system_prompt=LOCAL_GUIDE_SYSTEM,
        user_message=_trip_context(state),
        temperature=0.4,
    )
    steps = list(state.get("steps_completed", []))
    steps.append("local_guide")
    return {"local_guide": result, "steps_completed": steps}


# ── Node 12: Itinerary Agent — final synthesizer ──────────────────────────────

async def itinerary_node(state: TripPlanState) -> dict:
    logger.info("agent_running", agent="itinerary")
    import json

    context = (
        f"TRIP PARAMETERS:\n{_trip_context(state)}\n\n"
        f"DESTINATION INFO:\n{json.dumps(state.get('destination_info', {}), indent=2)}\n\n"
        f"WEATHER:\n{json.dumps(state.get('weather_info', {}), indent=2)}\n\n"
        f"FLIGHTS:\n{json.dumps(state.get('flight_options', [])[:2], indent=2)}\n\n"
        f"HOTELS:\n{json.dumps(state.get('hotel_options', [])[:2], indent=2)}\n\n"
        f"ACTIVITIES (top 8):\n{json.dumps(state.get('activities', [])[:8], indent=2)}\n\n"
        f"RESTAURANTS (top 4):\n{json.dumps(state.get('restaurants', [])[:4], indent=2)}\n\n"
        f"BUDGET:\n{json.dumps(state.get('budget_breakdown', {}), indent=2)}\n\n"
        f"LOCAL TIPS:\n{json.dumps(state.get('local_guide', {}), indent=2)}"
    )
    result = await call_agent(
        system_prompt=ITINERARY_SYSTEM,
        user_message=context,
        temperature=0.7,
    )
    steps = list(state.get("steps_completed", []))
    steps.append("itinerary")
    return {"itinerary": result, "steps_completed": steps}
