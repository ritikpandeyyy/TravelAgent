"""
Redis-backed conversation memory for multi-turn trip planning.
Stores the last N messages per user+trip combination.
"""
from __future__ import annotations

import json
from typing import Any

import redis.asyncio as aioredis
import structlog

logger = structlog.get_logger(__name__)

_MAX_MESSAGES = 20
_TTL_SECONDS = 60 * 60 * 24 * 7  # 7 days


def _key(user_id: str, trip_id: str | None) -> str:
    scope = trip_id or "general"
    return f"memory:{user_id}:{scope}"


async def load_history(redis: aioredis.Redis, user_id: str, trip_id: str | None) -> list[dict[str, Any]]:
    try:
        raw = await redis.get(_key(user_id, trip_id))
        return json.loads(raw) if raw else []
    except Exception as e:
        logger.warning("memory_load_error", error=str(e))
        return []


async def save_message(
    redis: aioredis.Redis,
    user_id: str,
    trip_id: str | None,
    role: str,
    content: str,
) -> None:
    try:
        key = _key(user_id, trip_id)
        history = await load_history(redis, user_id, trip_id)
        history.append({"role": role, "content": content})
        # Keep only the last N messages
        if len(history) > _MAX_MESSAGES:
            history = history[-_MAX_MESSAGES:]
        await redis.setex(key, _TTL_SECONDS, json.dumps(history))
    except Exception as e:
        logger.warning("memory_save_error", error=str(e))


async def clear_history(redis: aioredis.Redis, user_id: str, trip_id: str | None) -> None:
    try:
        await redis.delete(_key(user_id, trip_id))
    except Exception as e:
        logger.warning("memory_clear_error", error=str(e))
