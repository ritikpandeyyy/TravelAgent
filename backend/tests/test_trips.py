"""Tests for /api/trips CRUD endpoints."""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

from app.schemas.trip import TripListResponse, TripResponse


def _make_trip_response(user_id: uuid.UUID, trip_id: uuid.UUID | None = None) -> TripResponse:
    tid = trip_id or uuid.uuid4()
    now = datetime.now(timezone.utc)
    return TripResponse(
        id=tid,
        user_id=user_id,
        title="Tokyo Trip",
        destination="Tokyo, Japan",
        start_date=None,
        end_date=None,
        duration_days=None,
        budget_total=150000.0,
        budget_currency="INR",
        travel_style=None,
        group_size=1,
        interests=[],
        food_preferences=[],
        accessibility_needs=None,
        preferred_transport=None,
        status="planning",  # type: ignore[arg-type]
        notes=None,
        cover_image_url=None,
        is_public=False,
        created_at=now,
        updated_at=now,
    )


@pytest.mark.asyncio
async def test_create_trip(auth_client):
    client, user = auth_client
    trip_resp = _make_trip_response(user.id)

    with patch("app.api.v1.trips.TripService") as MockSvc:
        MockSvc.return_value.create_trip = AsyncMock(return_value=trip_resp)
        response = await client.post("/api/trips", json={
            "title": "Tokyo Trip",
            "destination": "Tokyo, Japan",
            "budget_total": 150000,
            "group_size": 1,
        })

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Tokyo Trip"
    assert data["destination"] == "Tokyo, Japan"


@pytest.mark.asyncio
async def test_create_trip_validation_error(auth_client):
    client, _ = auth_client
    # title too short (< 2 chars)
    response = await client.post("/api/trips", json={
        "title": "X",
        "destination": "Tokyo",
    })
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_trip_missing_required(auth_client):
    client, _ = auth_client
    # missing destination
    response = await client.post("/api/trips", json={"title": "My Trip"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_trips(auth_client):
    client, user = auth_client
    trip_resp = _make_trip_response(user.id)
    list_resp = TripListResponse(
        items=[trip_resp],
        total=1,
        page=1,
        page_size=10,
        total_pages=1,
    )

    with patch("app.api.v1.trips.TripService") as MockSvc:
        MockSvc.return_value.list_trips = AsyncMock(return_value=list_resp)
        response = await client.get("/api/trips")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1


@pytest.mark.asyncio
async def test_get_trip(auth_client):
    client, user = auth_client
    trip_id = uuid.uuid4()
    trip_resp = _make_trip_response(user.id, trip_id)

    with patch("app.api.v1.trips.TripService") as MockSvc:
        MockSvc.return_value.get_trip = AsyncMock(return_value=trip_resp)
        response = await client.get(f"/api/trips/{trip_id}")

    assert response.status_code == 200
    assert response.json()["id"] == str(trip_id)


@pytest.mark.asyncio
async def test_get_trip_not_found(auth_client):
    client, user = auth_client
    trip_id = uuid.uuid4()

    from fastapi import HTTPException
    with patch("app.api.v1.trips.TripService") as MockSvc:
        MockSvc.return_value.get_trip = AsyncMock(
            side_effect=HTTPException(status_code=404, detail="Trip not found")
        )
        response = await client.get(f"/api/trips/{trip_id}")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_trip(auth_client):
    client, user = auth_client
    trip_id = uuid.uuid4()
    trip_resp = _make_trip_response(user.id, trip_id)

    with patch("app.api.v1.trips.TripService") as MockSvc:
        MockSvc.return_value.update_trip = AsyncMock(return_value=trip_resp)
        response = await client.put(f"/api/trips/{trip_id}", json={
            "title": "Updated Tokyo Trip",
        })

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_delete_trip(auth_client):
    client, user = auth_client
    trip_id = uuid.uuid4()

    with patch("app.api.v1.trips.TripService") as MockSvc:
        MockSvc.return_value.delete_trip = AsyncMock(return_value=None)
        response = await client.delete(f"/api/trips/{trip_id}")

    assert response.status_code == 204


@pytest.mark.asyncio
async def test_trips_require_auth(client: AsyncClient):
    response = await client.get("/api/trips")
    assert response.status_code == 401
