import uuid
from math import ceil

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import TripStatus
from app.models.trip import Trip


class TripRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_by_id(self, trip_id: uuid.UUID, user_id: uuid.UUID) -> Trip | None:
        result = await self._db.execute(
            select(Trip).where(Trip.id == trip_id, Trip.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_id_public(self, trip_id: uuid.UUID) -> Trip | None:
        result = await self._db.execute(select(Trip).where(Trip.id == trip_id))
        return result.scalar_one_or_none()

    async def list_by_user(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        page_size: int = 10,
        status: TripStatus | None = None,
    ) -> tuple[list[Trip], int]:
        query = select(Trip).where(Trip.user_id == user_id)
        count_query = select(func.count()).select_from(Trip).where(Trip.user_id == user_id)

        if status:
            query = query.where(Trip.status == status)
            count_query = count_query.where(Trip.status == status)

        query = query.order_by(Trip.updated_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        total = (await self._db.execute(count_query)).scalar_one()
        trips = (await self._db.execute(query)).scalars().all()
        return list(trips), total

    async def create(self, user_id: uuid.UUID, **kwargs) -> Trip:
        trip = Trip(user_id=user_id, **kwargs)
        # Auto-calculate duration_days if both dates given
        if trip.start_date and trip.end_date:
            trip.duration_days = (trip.end_date - trip.start_date).days
        self._db.add(trip)
        await self._db.flush()
        await self._db.refresh(trip)
        return trip

    async def update(self, trip: Trip, **kwargs) -> Trip:
        for key, value in kwargs.items():
            if value is not None:
                setattr(trip, key, value)
        if trip.start_date and trip.end_date:
            trip.duration_days = (trip.end_date - trip.start_date).days
        await self._db.flush()
        await self._db.refresh(trip)
        return trip

    async def delete(self, trip: Trip) -> None:
        await self._db.delete(trip)
        await self._db.flush()
