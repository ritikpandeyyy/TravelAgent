"""
LangGraph orchestration graph for the VoyagerAI multi-agent pipeline.

Flow:
  START → planner → destination → weather → flight → hotel
        → activity → restaurant → budget → visa → packing
        → local_guide → itinerary → END

All imports are lazy so the local dev server starts without AI packages.
"""
from __future__ import annotations

import structlog

logger = structlog.get_logger(__name__)


def build_graph():
    """Build and compile the LangGraph StateGraph. Called lazily."""
    try:
        from langgraph.graph import StateGraph, END
    except ImportError as e:
        raise RuntimeError(
            "LangGraph not installed. Run the app inside Docker Compose."
        ) from e

    from app.agents.state import TripPlanState
    from app.agents.nodes import (
        planner_node,
        destination_node,
        weather_node,
        flight_node,
        hotel_node,
        activity_node,
        restaurant_node,
        budget_node,
        visa_node,
        packing_node,
        local_guide_node,
        itinerary_node,
    )

    graph = StateGraph(TripPlanState)

    # Register all nodes
    graph.add_node("planner",      planner_node)
    graph.add_node("destination",  destination_node)
    graph.add_node("weather",      weather_node)
    graph.add_node("flight",       flight_node)
    graph.add_node("hotel",        hotel_node)
    graph.add_node("activity",     activity_node)
    graph.add_node("restaurant",   restaurant_node)
    graph.add_node("budget",       budget_node)
    graph.add_node("visa",         visa_node)
    graph.add_node("packing",      packing_node)
    graph.add_node("local_guide",  local_guide_node)
    graph.add_node("itinerary",    itinerary_node)

    # Sequential edges
    graph.set_entry_point("planner")
    graph.add_edge("planner",     "destination")
    graph.add_edge("destination", "weather")
    graph.add_edge("weather",     "flight")
    graph.add_edge("flight",      "hotel")
    graph.add_edge("hotel",       "activity")
    graph.add_edge("activity",    "restaurant")
    graph.add_edge("restaurant",  "budget")
    graph.add_edge("budget",      "visa")
    graph.add_edge("visa",        "packing")
    graph.add_edge("packing",     "local_guide")
    graph.add_edge("local_guide", "itinerary")
    graph.add_edge("itinerary",   END)

    return graph.compile()


# Singleton — compiled once when first used
_compiled_graph = None


def get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
        logger.info("langgraph_compiled")
    return _compiled_graph
