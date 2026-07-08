"""
WebSocket endpoint for real-time bidirectional chat.

Route: WS /ws/chat?token=<access_token>

Client message format (JSON):
  {"message": "Remove museums from day 2", "trip_id": "abc123"}

Server event types:
  {"type": "typing"}                       — AI is thinking
  {"type": "message", "text": "..."}      — AI reply
  {"type": "error", "text": "..."}        — error occurred
  {"type": "history", "messages": [...]}  — sent once on connect

Authentication: token passed as query param (WebSocket API cannot send
custom headers from the browser).
"""
from __future__ import annotations

import uuid

import structlog
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.database.redis import get_redis_pool
from app.database.session import AsyncSessionLocal
from app.repositories.user_repository import UserRepository
from app.services.chat_service import ChatService
from app.websocket.connection_manager import manager

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["WebSocket"])


async def _authenticate_ws(token: str, db: AsyncSession):
    """Validate access token for WebSocket connections. Returns user or None."""
    try:
        payload = decode_token(token)
    except ValueError:
        return None

    if payload.get("type") != "access":
        return None

    return await UserRepository(db).get_by_id(uuid.UUID(payload["sub"]))


@router.websocket("/ws/chat")
async def websocket_chat(
    ws: WebSocket,
    token: str = Query(..., description="Access token for authentication"),
    trip_id: str | None = Query(default=None),
):
    """
    WebSocket chat endpoint. Authenticate then send/receive JSON messages.

    Connect example (JavaScript):
    ```js
    const ws = new WebSocket(`wss://yourdomain.com/ws/chat?token=${accessToken}`);
    ws.onmessage = (e) => console.log(JSON.parse(e.data));
    ws.send(JSON.stringify({ message: "Add a beach day to my Goa trip" }));
    ```
    """
    async with AsyncSessionLocal() as db:
        user = await _authenticate_ws(token, db)

    if not user or not user.is_active:
        await ws.close(code=4001, reason="Unauthorized")
        return

    user_id = str(user.id)
    await manager.connect(ws, user_id)

    # Get a Redis connection from the pool
    redis_pool = await get_redis_pool()

    svc = ChatService(redis=redis_pool)

    # Send conversation history on connect
    try:
        history = await svc.get_history(user_id, trip_id)
        await manager.send(ws, {
            "type": "history",
            "messages": history[-20:],
            "count": len(history),
        })
    except Exception as e:
        logger.warning("ws_history_send_failed", error=str(e))

    try:
        while True:
            data = await ws.receive_json()
            user_message: str = data.get("message", "").strip()
            msg_trip_id: str | None = data.get("trip_id", trip_id)

            if not user_message:
                await manager.send(ws, {"type": "error", "text": "Empty message"})
                continue

            # Indicate AI is processing
            await manager.send(ws, {"type": "typing"})

            try:
                reply = await svc.chat(
                    message=user_message,
                    user_id=user_id,
                    trip_id=msg_trip_id,
                )
                await manager.send(ws, {
                    "type": "message",
                    "text": reply,
                    "trip_id": msg_trip_id,
                })
            except Exception as e:
                logger.error("ws_chat_error", user_id=user_id, error=str(e))
                await manager.send(ws, {
                    "type": "error",
                    "text": f"Failed to process message: {str(e)}",
                })

    except WebSocketDisconnect:
        manager.disconnect(ws, user_id)
        logger.info("ws_client_disconnected", user_id=user_id)
    except Exception as e:
        logger.error("ws_unexpected_error", user_id=user_id, error=str(e))
        manager.disconnect(ws, user_id)
