"""Tests for /api/chat and /api/plan/stream endpoints."""
import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_chat_requires_auth(client: AsyncClient):
    response = await client.post("/api/chat", json={"message": "Hello"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_chat_reply(auth_client):
    client, user = auth_client
    with patch("app.api.v1.chat.ChatService") as MockSvc:
        MockSvc.return_value.chat = AsyncMock(return_value="Great choice! Tokyo is amazing.")
        response = await client.post("/api/chat", json={
            "message": "Tell me about Tokyo",
            "trip_id": None,
        })
    assert response.status_code == 200
    data = response.json()
    assert "reply" in data
    assert data["reply"] == "Great choice! Tokyo is amazing."


@pytest.mark.asyncio
async def test_chat_with_trip_id(auth_client):
    client, user = auth_client
    with patch("app.api.v1.chat.ChatService") as MockSvc:
        MockSvc.return_value.chat = AsyncMock(return_value="I can help adjust that!")
        response = await client.post("/api/chat", json={
            "message": "What should I pack for Japan?",
            "trip_id": "test-trip-123",
        })
    assert response.status_code == 200
    assert response.json()["trip_id"] == "test-trip-123"


@pytest.mark.asyncio
async def test_get_chat_history(auth_client):
    client, user = auth_client
    fake_history = [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello!"},
    ]
    with patch("app.api.v1.chat.ChatService") as MockSvc:
        MockSvc.return_value.get_history = AsyncMock(return_value=fake_history)
        response = await client.get("/api/chat/history")
    assert response.status_code == 200
    data = response.json()
    assert "messages" in data
    assert data["count"] == 2


@pytest.mark.asyncio
async def test_clear_chat_history(auth_client):
    client, user = auth_client
    with patch("app.api.v1.chat.ChatService") as MockSvc:
        MockSvc.return_value.clear_history = AsyncMock(return_value=None)
        response = await client.delete("/api/chat/history")
    assert response.status_code == 200
    assert response.json()["success"] is True


@pytest.mark.asyncio
async def test_chat_history_requires_auth(client: AsyncClient):
    response = await client.get("/api/chat/history")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_plan_stream_requires_token(client: AsyncClient):
    # Missing token query param → 422 (missing required param)
    response = await client.get("/api/plan/stream?message=PlanmytriptoTokyofor7days")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_plan_stream_invalid_token(client: AsyncClient):
    response = await client.get(
        "/api/plan/stream?message=PlanmytriptoTokyofor7days&token=bad-token"
    )
    assert response.status_code == 401
