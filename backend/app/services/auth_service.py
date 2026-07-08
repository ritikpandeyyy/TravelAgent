import structlog
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

import redis.asyncio as aioredis

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest, TokenResponse

logger = structlog.get_logger(__name__)

_REFRESH_TTL = settings.REFRESH_TOKEN_EXPIRE_DAYS * 86_400  # seconds


def _redis_key(jti: str) -> str:
    return f"refresh_token:{jti}"


class AuthService:
    def __init__(self, db: AsyncSession, redis: aioredis.Redis) -> None:
        self._repo = UserRepository(db)
        self._redis = redis

    async def register(self, data: RegisterRequest) -> User:
        if await self._repo.get_by_email(data.email):
            raise HTTPException(status.HTTP_409_CONFLICT, detail="Email already registered")
        if await self._repo.get_by_username(data.username):
            raise HTTPException(status.HTTP_409_CONFLICT, detail="Username already taken")

        user = await self._repo.create(
            email=data.email,
            username=data.username,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
        )
        logger.info("user_registered", user_id=str(user.id), email=user.email)
        return user

    async def login(self, email: str, password: str) -> TokenResponse:
        user = await self._repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
        if not user.is_active:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Account is disabled")

        return await self._issue_tokens(user)

    async def refresh(self, token: str) -> TokenResponse:
        try:
            payload = decode_token(token)
        except ValueError:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

        if payload.get("type") != "refresh":
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Not a refresh token")

        jti = payload.get("jti", "")
        stored = await self._redis.get(_redis_key(jti))
        if not stored:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired or revoked")

        user = await self._repo.get_by_id(payload["sub"])
        if not user or not user.is_active:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="User not found or disabled")

        # Rotate: revoke old token, issue new pair
        await self._redis.delete(_redis_key(jti))
        return await self._issue_tokens(user)

    async def logout(self, token: str) -> None:
        try:
            payload = decode_token(token)
            jti = payload.get("jti", "")
            await self._redis.delete(_redis_key(jti))
        except ValueError:
            pass  # already invalid, nothing to revoke

    async def get_user_by_id(self, user_id) -> User | None:
        return await self._repo.get_by_id(user_id)

    async def _issue_tokens(self, user: User) -> TokenResponse:
        access = create_access_token(str(user.id))
        refresh, jti = create_refresh_token(str(user.id))
        await self._redis.setex(_redis_key(jti), _REFRESH_TTL, str(user.id))
        logger.info("tokens_issued", user_id=str(user.id))
        return TokenResponse(
            access_token=access,
            refresh_token=refresh,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
