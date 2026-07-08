"""
Base utilities for all agent nodes.
All LangChain imports are lazy so the backend starts without AI packages installed locally.
"""
from __future__ import annotations

import json
import re
import structlog

logger = structlog.get_logger(__name__)


def _get_llm(temperature: float = 0.7):
    """Lazy-load the configured LLM. Raises RuntimeError if packages missing."""
    try:
        from app.core.ai import get_llm
        return get_llm(temperature=temperature)
    except ImportError as e:
        raise RuntimeError(
            "AI packages not installed. Start the app via Docker Compose."
        ) from e


def extract_json(text: str) -> dict:
    """
    Robustly pull a JSON object out of an LLM response.
    Handles markdown code fences and leading/trailing text.
    """
    # Strip markdown fences
    text = re.sub(r"```(?:json)?", "", text).strip()
    # Find first { ... }
    start = text.find("{")
    end = text.rfind("}") + 1
    if start == -1 or end == 0:
        raise ValueError(f"No JSON object found in response: {text[:200]}")
    return json.loads(text[start:end])


async def call_agent(system_prompt: str, user_message: str, temperature: float = 0.7) -> dict:
    """Call the LLM with a system + user message pair and parse the JSON response."""
    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        llm = _get_llm(temperature=temperature)
        messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_message)]
        response = await llm.ainvoke(messages)
        return extract_json(response.content)
    except Exception as e:
        logger.error("agent_call_failed", error=str(e))
        raise
