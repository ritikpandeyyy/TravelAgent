"""
In-memory WebSocket connection registry.
Supports multiple concurrent connections per user (e.g. multiple browser tabs).
"""
from __future__ import annotations

import structlog
from fastapi import WebSocket

logger = structlog.get_logger(__name__)


class ConnectionManager:
    def __init__(self) -> None:
        # user_id → list of active WebSocket connections
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, ws: WebSocket, user_id: str) -> None:
        await ws.accept()
        self._connections.setdefault(user_id, []).append(ws)
        logger.info("ws_connected", user_id=user_id, total=len(self._connections[user_id]))

    def disconnect(self, ws: WebSocket, user_id: str) -> None:
        conns = self._connections.get(user_id, [])
        if ws in conns:
            conns.remove(ws)
        if not conns:
            self._connections.pop(user_id, None)
        logger.info("ws_disconnected", user_id=user_id)

    async def send(self, ws: WebSocket, data: dict) -> None:
        try:
            await ws.send_json(data)
        except Exception as e:
            logger.warning("ws_send_failed", error=str(e))

    async def broadcast_to_user(self, user_id: str, data: dict) -> None:
        for ws in list(self._connections.get(user_id, [])):
            await self.send(ws, data)

    def active_count(self) -> int:
        return sum(len(v) for v in self._connections.values())


# Module-level singleton shared across all requests
manager = ConnectionManager()
