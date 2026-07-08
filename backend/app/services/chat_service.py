"""
Chat service — handles conversational travel assistance with Redis-backed memory.

Two modes:
  - general  : answers travel questions using LLM + conversation history
  - streaming : yields SSE events as each agent completes (used by /plan/stream)
"""
from __future__ import annotations

import json
from typing import Any, AsyncGenerator

import structlog
import redis.asyncio as aioredis

from app.agents.memory import load_history, save_message
from app.websocket.events import agent_done, plan_complete, plan_error, heartbeat

logger = structlog.get_logger(__name__)

CHAT_SYSTEM = """You are VoyagerAI, a friendly and knowledgeable AI travel assistant.

Your role:
- Answer travel questions clearly and concisely
- Help users refine or modify their travel plans
- Suggest alternatives when asked (different hotels, activities, routes)
- Provide practical local tips, visa info, budget advice

Guidelines:
- Always consider the conversation history for context
- Be specific — give real place names, approximate prices (in INR), time estimates
- Keep replies under 4 paragraphs unless a full breakdown is explicitly requested
- If the user asks to modify a plan say what you changed and why
"""


class ChatService:
    def __init__(self, redis: aioredis.Redis) -> None:
        self._redis = redis

    async def chat(
        self,
        message: str,
        user_id: str,
        trip_id: str | None = None,
    ) -> str:
        """Single-turn chat with conversation memory. Returns the assistant reply."""
        try:
            from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
        except ImportError:
            return (
                "AI packages are not available in this environment. "
                "Run the app inside Docker Compose to enable chat."
            )

        from app.core.ai import get_llm

        history = await load_history(self._redis, user_id, trip_id)

        # Build message list: system + last 10 turns + new user message
        messages: list[Any] = [SystemMessage(content=CHAT_SYSTEM)]
        for entry in history[-10:]:
            if entry["role"] == "user":
                messages.append(HumanMessage(content=entry["content"]))
            else:
                messages.append(AIMessage(content=entry["content"]))
        messages.append(HumanMessage(content=message))

        try:
            llm = get_llm(temperature=0.7)
            response = await llm.ainvoke(messages)
            reply: str = response.content
        except Exception as e:
            logger.error("chat_llm_error", user_id=user_id, error=str(e))
            reply = f"Sorry, I couldn't process your request right now. Error: {str(e)}"

        await save_message(self._redis, user_id, trip_id, "user", message)
        await save_message(self._redis, user_id, trip_id, "assistant", reply)

        return reply

    async def stream_plan(
        self,
        message: str,
        user_id: str,
        trip_id: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """
        Yields SSE-formatted strings as each agent node completes.
        Uses LangGraph's astream() so the client sees real-time progress.
        """
        try:
            from app.agents.graph import get_graph
        except RuntimeError as e:
            yield plan_error(str(e))
            return

        initial_state: dict[str, Any] = {
            "user_request": message,
            "user_id": user_id,
            "trip_id": trip_id,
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

        try:
            graph = get_graph()
            final_state: dict[str, Any] = initial_state.copy()

            async for chunk in graph.astream(initial_state):
                for node_name, node_output in chunk.items():
                    # Update final_state with latest output from each node
                    final_state.update(node_output)
                    yield agent_done(node_name, node_output)

            yield plan_complete(final_state)

        except Exception as e:
            logger.error("stream_plan_error", user_id=user_id, error=str(e))
            yield plan_error(str(e))

    async def get_history(self, user_id: str, trip_id: str | None) -> list[dict]:
        return await load_history(self._redis, user_id, trip_id)

    async def clear_history(self, user_id: str, trip_id: str | None) -> None:
        from app.agents.memory import clear_history
        await clear_history(self._redis, user_id, trip_id)
