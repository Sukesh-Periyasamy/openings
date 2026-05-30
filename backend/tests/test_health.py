"""Tests for the health check endpoint."""

from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from backend.api.main import app


@pytest_asyncio.fixture
async def client():
    """Create an async test client for the FastAPI app."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health_endpoint_returns_ok_when_db_connected(client):
    """Health endpoint returns status ok and db_connected true when DB is reachable."""
    mock_db = AsyncMock()
    mock_db.command = AsyncMock(return_value={"ok": 1})

    with patch("backend.api.routes.health.get_database", return_value=mock_db):
        response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["db_connected"] is True
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_health_endpoint_returns_db_disconnected_on_error(client):
    """Health endpoint returns db_connected false when DB ping fails."""
    with patch(
        "backend.api.routes.health.get_database",
        side_effect=RuntimeError("Database not initialized"),
    ):
        response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["db_connected"] is False
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_health_endpoint_returns_db_disconnected_on_ping_failure(client):
    """Health endpoint returns db_connected false when DB ping command fails."""
    mock_db = AsyncMock()
    mock_db.command = AsyncMock(side_effect=Exception("Connection refused"))

    with patch("backend.api.routes.health.get_database", return_value=mock_db):
        response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["db_connected"] is False
    assert "timestamp" in data
