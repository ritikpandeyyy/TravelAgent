"""
SSE / WebSocket event payload helpers.
All events share a common envelope:
  {"event": "<type>", ...}
"""
from __future__ import annotations

import json
from typing import Any


def agent_start(agent: str) -> str:
    return _sse({"event": "agent_start", "agent": agent})


def agent_done(agent: str, data: dict[str, Any]) -> str:
    return _sse({"event": "agent_done", "agent": agent, "data": _strip(data)})


def plan_complete(final_state: dict[str, Any]) -> str:
    return _sse({"event": "complete", "agents_completed": final_state.get("steps_completed", [])})


def plan_error(message: str) -> str:
    return _sse({"event": "error", "message": message})


def heartbeat() -> str:
    return _sse({"event": "ping"})


def _sse(payload: dict[str, Any]) -> str:
    """Format dict as a single SSE message."""
    return f"data: {json.dumps(payload)}\n\n"


def _strip(state: dict[str, Any]) -> dict[str, Any]:
    """Remove internal fields not relevant to the client."""
    skip = {"user_id", "trip_id", "error", "user_request", "nationality", "steps_completed"}
    return {k: v for k, v in state.items() if k not in skip and v not in (None, [], {}, "")}
