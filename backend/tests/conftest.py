import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.security import create_access_token
from app.dependencies.auth import get_current_user


def _make_user(
    user_id: str | None = None,
    email: str = "test@example.com",
    username: str = "testuser",
) -> MagicMock:
    user = MagicMock()
    user.id = uuid.UUID(user_id or "00000000-0000-0000-0000-000000000001")
    user.email = email
    user.username = username
    user.full_name = "Test User"
    user.is_active = True
    user.is_verified = True
    user.avatar_url = None
    user.created_at = datetime.now(timezone.utc)
    user.updated_at = datetime.now(timezone.utc)
    return user


@pytest_asyncio.fixture
async def client():
    """Unauthenticated test client."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as c:
        yield c


@pytest_asyncio.fixture
async def auth_client():
    """Authenticated test client with dependency override for get_current_user."""
    fake_user = _make_user()

    async def _override_user():
        return fake_user

    app.dependency_overrides[get_current_user] = _override_user
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as c:
            yield c, fake_user
    finally:
        app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def fake_user():
    return _make_user()


@pytest.fixture
def access_token(fake_user):
    return create_access_token(str(fake_user.id))


@pytest.fixture
def auth_headers(access_token):
    return {"Authorization": f"Bearer {access_token}"}
