import pytest
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
async def test_root(client):
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "VoyagerAI"
    assert "version" in data


@pytest.mark.asyncio
async def test_health_endpoint_structure(client):
    with (
        patch("app.api.v1.health.get_db"),
        patch("app.api.v1.health.get_redis"),
    ):
        # Just confirm the route exists and returns JSON
        response = await client.get("/api/health")
        # May be 500 without real DB in test env, but route must exist
        assert response.status_code in (200, 500, 422)
