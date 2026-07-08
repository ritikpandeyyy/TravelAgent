import uuid
from math import ceil

import structlog
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

import redis.asyncio as aioredis

from app.models.enums import TripStatus
from app.models.trip import Trip
from app.repositories.trip_repository import TripRepository
from app.schemas.trip import TripCreate, TripListResponse, TripResponse, TripUpdate
from app.services.cache_service import CacheService

logger = structlog.get_logger(__name__)

_TRIP_TTL = 600       # 10 min per-trip cache
_LIST_TTL = 120       # 2 min list cache


def _trip_key(trip_id: uuid.UUID) -> str:
    return f"trip:{trip_id}"

def _list_key(user_id: uuid.UUID, page: int, page_size: int, status: str | None) -> str:
    return f"trips:user:{user_id}:p{page}:ps{page_size}:s{status}"


class TripService:
    def __init__(self, db: AsyncSession, redis: aioredis.Redis) -> None:
        self._repo = TripRepository(db)
        self._cache = CacheService(redis)

    async def create_trip(self, user_id: uuid.UUID, data: TripCreate) -> TripResponse:
        trip = await self._repo.create(user_id=user_id, **data.model_dump())
        await self._cache.delete_pattern(f"trips:user:{user_id}:*")
        logger.info("trip_created", trip_id=str(trip.id), user_id=str(user_id))
        return TripResponse.model_validate(trip)

    async def list_trips(
        self,
        user_id: uuid.UUID,
        page: int,
        page_size: int,
        status: TripStatus | None,
    ) -> TripListResponse:
        cache_key = _list_key(user_id, page, page_size, status)
        cached = await self._cache.get(cache_key)
        if cached:
            return TripListResponse(**cached)

        trips, total = await self._repo.list_by_user(user_id, page, page_size, status)
        result = TripListResponse(
            items=[TripResponse.model_validate(t) for t in trips],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=ceil(total / page_size) if total else 0,
        )
        await self._cache.set(cache_key, result.model_dump(), ttl=_LIST_TTL)
        return result

    async def get_trip(self, trip_id: uuid.UUID, user_id: uuid.UUID) -> TripResponse:
        cached = await self._cache.get(_trip_key(trip_id))
        if cached:
            return TripResponse(**cached)

        trip = await self._repo.get_by_id(trip_id, user_id)
        if not trip:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Trip not found")

        result = TripResponse.model_validate(trip)
        await self._cache.set(_trip_key(trip_id), result.model_dump(), ttl=_TRIP_TTL)
        return result

    async def update_trip(
        self, trip_id: uuid.UUID, user_id: uuid.UUID, data: TripUpdate,
    ) -> TripResponse:
        trip = await self._repo.get_by_id(trip_id, user_id)
        if not trip:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Trip not found")

        updates = data.model_dump(exclude_unset=True)
        trip = await self._repo.update(trip, **updates)

        await self._cache.delete(_trip_key(trip_id))
        await self._cache.delete_pattern(f"trips:user:{user_id}:*")
        logger.info("trip_updated", trip_id=str(trip_id), user_id=str(user_id))
        return TripResponse.model_validate(trip)

    async def delete_trip(self, trip_id: uuid.UUID, user_id: uuid.UUID) -> None:
        trip = await self._repo.get_by_id(trip_id, user_id)
        if not trip:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Trip not found")

        await self._repo.delete(trip)
        await self._cache.delete(_trip_key(trip_id))
        await self._cache.delete_pattern(f"trips:user:{user_id}:*")
        logger.info("trip_deleted", trip_id=str(trip_id), user_id=str(user_id))
