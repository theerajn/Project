"""
Integration tests for the reminder API endpoints.
"""

import pytest
from datetime import date, timedelta
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest.mark.asyncio
async def test_health_check():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_create_reminder_missing_contact():
    """Should fail when neither email nor phone is provided."""
    journey = (date.today() + timedelta(days=70)).isoformat()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/reminders/",
            json={"journey_date": journey},
        )
    assert resp.status_code == 422  # Pydantic validation error


@pytest.mark.asyncio
async def test_create_reminder_journey_too_soon():
    """Should fail when journey date is fewer than 61 days from today."""
    journey = (date.today() + timedelta(days=30)).isoformat()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/reminders/",
            json={"email": "test@example.com", "journey_date": journey},
        )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_get_nonexistent_reminder():
    import uuid
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get(f"/api/v1/reminders/{uuid.uuid4()}")
    assert resp.status_code == 404
