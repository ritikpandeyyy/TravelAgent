"""
Chat API — REST endpoint + SSE streaming plan generation.

Routes:
  POST /api/chat          → single-turn conversational reply (memory-backed)
  GET  /api/chat/history  → fetch conversation history
  DELETE /api/chat/history → clear conversation history
  GET  /api/plan/stream   → SSE: real-time agent progress while plan is generated
"""
from __future__ import annotations

import uuid

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.database.redis import get_redis
from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.plan import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

router = APIRouter(tags=["Chat"])


# ─── Dependency helpers ───────────────────────────────────────────────────────

def _svc(redis: aioredis.Redis = Depends(get_redis)) -> ChatService:
    return ChatService(redis=redis)


async def _user_from_token(
    token: str,
    db: AsyncSession,
) -> User:
    """Authenticate a raw Bearer token (used by SSE/WebSocket query-param auth)."""
    try:
        payload = decode_token(token)
    except ValueError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    if payload.get("type") != "access":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Not an access token")

    user = await UserRepository(db).get_by_id(uuid.UUID(payload["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    return user


# ─── REST chat ────────────────────────────────────────────────────────────────

_RATE_LIMIT_RESPONSE = {429: {"description": "Rate limit exceeded (20 req/min per IP)"}}


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Chat with VoyagerAI assistant",
    responses=_RATE_LIMIT_RESPONSE,
)
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    svc: ChatService = Depends(_svc),
) -> ChatResponse:
    """
    Send a message to the AI travel assistant.
    Conversation history is automatically loaded and saved per user+trip.

    Examples:
    - "What's the best time to visit Japan?"
    - "Remove the museum visit on day 2"
    - "Can you suggest a cheaper hotel option?"
    """
    reply = await svc.chat(
        message=request.message,
        user_id=str(current_user.id),
        trip_id=request.trip_id,
    )
    return ChatResponse(reply=reply, trip_id=request.trip_id)


@router.get("/chat/history", summary="Get conversation history")
async def get_chat_history(
    trip_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    svc: ChatService = Depends(_svc),
) -> dict:
    history = await svc.get_history(str(current_user.id), trip_id)
    return {"messages": history, "count": len(history)}


@router.delete("/chat/history", summary="Clear conversation history")
async def clear_chat_history(
    trip_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    svc: ChatService = Depends(_svc),
) -> dict:
    await svc.clear_history(str(current_user.id), trip_id)
    return {"success": True, "message": "Conversation history cleared"}


# ─── SSE streaming plan ───────────────────────────────────────────────────────

@router.get("/plan/stream", summary="Stream plan generation via SSE")
async def stream_plan(
    message: str = Query(..., min_length=10, description="Natural language trip request"),
    trip_id: str | None = Query(default=None),
    token: str = Query(..., description="Bearer access token (EventSource cannot send headers)"),
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
):
    """
    Server-Sent Events endpoint. Each agent completion is pushed as an event:

    ```
    data: {"event": "agent_done", "agent": "planner", "data": {...}}
    data: {"event": "agent_done", "agent": "destination", "data": {...}}
    ...
    data: {"event": "complete", "agents_completed": [...]}
    ```

    Connect with:
    ```js
    const es = new EventSource(`/api/plan/stream?message=...&token=${accessToken}`);
    es.onmessage = (e) => console.log(JSON.parse(e.data));
    ```
    """
    user = await _user_from_token(token, db)
    svc = ChatService(redis=redis)

    async def event_generator():
        async for chunk in svc.stream_plan(message, str(user.id), trip_id):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable nginx buffering for SSE
            "Connection": "keep-alive",
        },
    )
