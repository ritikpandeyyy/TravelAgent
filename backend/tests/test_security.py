"""Tests for JWT security edge cases."""
import uuid

import pytest
from httpx import AsyncClient

from app.core.security import create_access_token, create_refresh_token, decode_token


# ─── Unit tests for token creation/decoding ───────────────────────────────────

def test_access_token_has_correct_type():
    user_id = str(uuid.uuid4())
    token = create_access_token(user_id)
    payload = decode_token(token)
    assert payload["sub"] == user_id
    assert payload["type"] == "access"


def test_refresh_token_has_correct_type():
    user_id = str(uuid.uuid4())
    token, jti = create_refresh_token(user_id)
    payload = decode_token(token)
    assert payload["type"] == "refresh"
    assert payload["jti"] == jti
    assert payload["sub"] == user_id


def test_decode_invalid_token_raises():
    with pytest.raises(ValueError):
        decode_token("not.a.valid.token")


def test_decode_tampered_token_raises():
    token = create_access_token(str(uuid.uuid4()))
    tampered = token[:-5] + "XXXXX"
    with pytest.raises(ValueError):
        decode_token(tampered)


# ─── Integration tests for auth endpoints ─────────────────────────────────────

@pytest.mark.asyncio
async def test_missing_bearer_returns_401(client: AsyncClient):
    response = await client.get("/api/trips")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_malformed_token_returns_401(client: AsyncClient):
    response = await client.get(
        "/api/trips",
        headers={"Authorization": "Bearer this-is-not-a-jwt"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token_rejected_for_api_access(client: AsyncClient):
    """A refresh token must not grant access to protected endpoints."""
    refresh, _ = create_refresh_token(str(uuid.uuid4()))
    response = await client.get(
        "/api/trips",
        headers={"Authorization": f"Bearer {refresh}"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_valid_token_with_unknown_user_returns_401(client: AsyncClient):
    """A structurally valid token with unknown user should return 401, not 500."""
    from unittest.mock import AsyncMock, patch

    token = create_access_token(str(uuid.uuid4()))
    with patch("app.dependencies.auth.UserRepository") as MockRepo:
        MockRepo.return_value.get_by_id = AsyncMock(return_value=None)
        response = await client.get(
            "/api/trips",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_health_endpoint_is_public(client: AsyncClient):
    response = await client.get("/api/health")
    assert response.status_code == 200
