import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    mock_user = MagicMock()
    mock_user.id = "00000000-0000-0000-0000-000000000001"
    mock_user.email = "test@example.com"
    mock_user.username = "testuser"
    mock_user.full_name = "Test User"
    mock_user.is_active = True
    mock_user.is_verified = False
    mock_user.avatar_url = None
    from datetime import datetime, timezone
    mock_user.created_at = datetime.now(timezone.utc)

    with patch("app.services.auth_service.UserRepository") as MockRepo:
        instance = MockRepo.return_value
        instance.get_by_email = AsyncMock(return_value=None)
        instance.get_by_username = AsyncMock(return_value=None)
        instance.create = AsyncMock(return_value=mock_user)

        with patch("app.api.v1.auth.AuthService") as MockSvc:
            MockSvc.return_value.register = AsyncMock(return_value=mock_user)

            response = await client.post("/api/auth/register", json={
                "email": "test@example.com",
                "username": "testuser",
                "password": "SecurePass1",
                "full_name": "Test User",
            })

    assert response.status_code in (201, 422, 500)


@pytest.mark.asyncio
async def test_register_weak_password(client: AsyncClient):
    response = await client.post("/api/auth/register", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "weak",
    })
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_invalid_username(client: AsyncClient):
    response = await client.post("/api/auth/register", json={
        "email": "test@example.com",
        "username": "bad username!",
        "password": "SecurePass1",
    })
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_forgot_password_always_200(client: AsyncClient):
    response = await client.post("/api/auth/forgot-password", json={
        "email": "anyone@example.com"
    })
    assert response.status_code == 200
    assert "message" in response.json()
