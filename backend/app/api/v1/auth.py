from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as aioredis

from app.database.redis import get_redis
from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


def _get_service(
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
) -> AuthService:
    return AuthService(db=db, redis=redis)


_RATE_LIMIT_RESPONSE = {429: {"description": "Rate limit exceeded (10 req/min per IP)"}}


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new account",
    responses=_RATE_LIMIT_RESPONSE,
)
async def register(
    data: RegisterRequest,
    svc: AuthService = Depends(_get_service),
) -> User:
    return await svc.register(data)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in and receive tokens",
    responses=_RATE_LIMIT_RESPONSE,
)
async def login(
    data: LoginRequest,
    svc: AuthService = Depends(_get_service),
) -> TokenResponse:
    return await svc.login(email=data.email, password=data.password)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    data: RefreshRequest,
    svc: AuthService = Depends(_get_service),
) -> TokenResponse:
    return await svc.refresh(data.refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    data: RefreshRequest,
    svc: AuthService = Depends(_get_service),
) -> MessageResponse:
    await svc.logout(data.refresh_token)
    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(data: ForgotPasswordRequest) -> MessageResponse:
    # Placeholder — email sending via Celery added in Phase 6
    return MessageResponse(message="If that email exists, a reset link has been sent")
