import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as aioredis

from app.database.redis import get_redis
from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.enums import TripStatus
from app.models.user import User
from app.schemas.trip import TripCreate, TripListResponse, TripResponse, TripUpdate
from app.services.trip_service import TripService

router = APIRouter(prefix="/trips", tags=["Trips"])


def _svc(
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
) -> TripService:
    return TripService(db=db, redis=redis)


@router.post("", response_model=TripResponse, status_code=status.HTTP_201_CREATED)
async def create_trip(
    data: TripCreate,
    current_user: User = Depends(get_current_user),
    svc: TripService = Depends(_svc),
) -> TripResponse:
    return await svc.create_trip(user_id=current_user.id, data=data)


@router.get("", response_model=TripListResponse)
async def list_trips(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    status: TripStatus | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    svc: TripService = Depends(_svc),
) -> TripListResponse:
    return await svc.list_trips(
        user_id=current_user.id, page=page, page_size=page_size, status=status,
    )


@router.get("/{trip_id}", response_model=TripResponse)
async def get_trip(
    trip_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    svc: TripService = Depends(_svc),
) -> TripResponse:
    return await svc.get_trip(trip_id=trip_id, user_id=current_user.id)


@router.put("/{trip_id}", response_model=TripResponse)
async def update_trip(
    trip_id: uuid.UUID,
    data: TripUpdate,
    current_user: User = Depends(get_current_user),
    svc: TripService = Depends(_svc),
) -> TripResponse:
    return await svc.update_trip(trip_id=trip_id, user_id=current_user.id, data=data)


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_trip(
    trip_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    svc: TripService = Depends(_svc),
) -> None:
    await svc.delete_trip(trip_id=trip_id, user_id=current_user.id)
