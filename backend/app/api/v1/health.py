from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

import redis.asyncio as aioredis

from app.core.config import settings
from app.database.session import get_db
from app.database.redis import get_redis

router = APIRouter()


@router.get(
    "/health",
    summary="Health check",
    description=(
        "Returns the health of the API and its dependencies (PostgreSQL, Redis). "
        "Used by Docker healthchecks and load balancers. **No authentication required.**"
    ),
    response_description="Service health status",
)
async def health_check(
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
) -> dict:
    services: dict[str, str] = {}

    try:
        await db.execute(text("SELECT 1"))
        services["database"] = "healthy"
    except Exception as e:
        services["database"] = f"unhealthy: {e}"

    try:
        await redis.ping()
        services["redis"] = "healthy"
    except Exception as e:
        services["redis"] = f"unhealthy: {e}"

    overall = "healthy" if all(v == "healthy" for v in services.values()) else "degraded"

    return {
        "status": overall,
        "version": settings.APP_VERSION,
        "services": services,
    }
