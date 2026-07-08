"""Tests for /api/exports/* endpoints."""
import pytest
from unittest.mock import MagicMock, patch
from httpx import AsyncClient


FAKE_PLAN = {
    "destination": "Tokyo, Japan",
    "duration_days": 7,
    "budget_inr": 150000,
    "travel_style": "leisure",
    "itinerary": {"days": []},
    "budget_breakdown": {},
    "packing_list": [],
    "agents_completed": [],
    "generated_at": "2026-07-01T00:00:00Z",
}


@pytest.mark.asyncio
async def test_exports_require_auth(client: AsyncClient):
    for endpoint in ["/api/exports/pdf", "/api/exports/calendar", "/api/exports/email"]:
        response = await client.post(endpoint, json={"plan_data": FAKE_PLAN})
        assert response.status_code == 401, f"{endpoint} should require auth"


@pytest.mark.asyncio
async def test_enqueue_pdf(auth_client):
    client, user = auth_client
    fake_task = MagicMock()
    fake_task.id = "task-pdf-123"

    with patch("app.api.v1.exports.generate_pdf") as mock_pdf:
        mock_pdf.delay.return_value = fake_task
        response = await client.post("/api/exports/pdf", json={
            "trip_id": "trip-1",
            "plan_data": FAKE_PLAN,
        })

    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == "task-pdf-123"
    assert data["status"] == "pending"


@pytest.mark.asyncio
async def test_enqueue_calendar(auth_client):
    client, user = auth_client
    fake_task = MagicMock()
    fake_task.id = "task-cal-456"

    with patch("app.api.v1.exports.export_calendar") as mock_cal:
        mock_cal.delay.return_value = fake_task
        response = await client.post("/api/exports/calendar", json={
            "trip_id": "trip-1",
            "plan_data": FAKE_PLAN,
        })

    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == "task-cal-456"


@pytest.mark.asyncio
async def test_enqueue_email(auth_client):
    client, user = auth_client
    fake_task = MagicMock()
    fake_task.id = "task-email-789"

    with patch("app.api.v1.exports.send_email") as mock_email:
        mock_email.apply_async.return_value = fake_task
        response = await client.post("/api/exports/email", json={
            "to_email": "user@example.com",
            "subject": "Your Tokyo Trip Plan",
            "plan_data": FAKE_PLAN,
            "attach_pdf": False,
        })

    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == "task-email-789"


@pytest.mark.asyncio
async def test_task_status_pending(auth_client):
    client, user = auth_client

    with patch("app.api.v1.exports.AsyncResult") as MockResult:
        mock_result = MagicMock()
        mock_result.state = "PENDING"
        mock_result.successful.return_value = False
        mock_result.failed.return_value = False
        MockResult.return_value = mock_result

        response = await client.get("/api/exports/status/some-task-id")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "pending"
    assert data["task_id"] == "some-task-id"


@pytest.mark.asyncio
async def test_task_status_success(auth_client):
    client, user = auth_client

    with patch("app.api.v1.exports.AsyncResult") as MockResult:
        mock_result = MagicMock()
        mock_result.state = "SUCCESS"
        mock_result.successful.return_value = True
        mock_result.failed.return_value = False
        mock_result.result = {"filename": "trip.pdf"}
        MockResult.return_value = mock_result

        response = await client.get("/api/exports/status/done-task-id")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["result"] == {"filename": "trip.pdf"}


@pytest.mark.asyncio
async def test_download_not_found(auth_client):
    client, user = auth_client

    with patch("app.api.v1.exports._get_export", return_value=None):
        response = await client.get("/api/exports/download/nonexistent-task")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_download_success(auth_client):
    client, user = auth_client
    fake_pdf = b"%PDF-1.4 fake content"

    with patch("app.api.v1.exports._get_export", return_value=(fake_pdf, "application/pdf", "trip.pdf")):
        response = await client.get("/api/exports/download/valid-task-id")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert b"fake content" in response.content
