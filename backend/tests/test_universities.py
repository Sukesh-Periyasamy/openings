"""Tests for the universities endpoint."""

from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from backend.api.main import app


@pytest_asyncio.fixture
async def client():
    """Create an async test client for the FastAPI app."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_universities_returns_all_records(client):
    """GET /universities returns all university documents with _id as string."""
    oid1 = ObjectId()
    oid2 = ObjectId()
    mock_docs = [
        {
            "_id": oid1,
            "name": "Technical University of Munich",
            "short_name": "TUM",
            "country": "Germany",
            "city": "Munich",
            "website": "https://www.tum.de",
            "admission_urls": ["https://www.tum.de/en/studies/application"],
        },
        {
            "_id": oid2,
            "name": "IIT Bombay",
            "short_name": "IITB",
            "country": "India",
            "city": "Mumbai",
            "website": "https://www.iitb.ac.in",
            "admission_urls": ["https://www.iitb.ac.in/newacadhome/admissions.jsp"],
        },
    ]

    mock_cursor = AsyncMock()
    mock_cursor.__aiter__ = lambda self: self
    mock_cursor._docs = list(mock_docs)
    mock_cursor.__anext__ = AsyncMock(
        side_effect=lambda: mock_cursor._docs.pop(0)
        if mock_cursor._docs
        else (_ for _ in ()).throw(StopAsyncIteration)
    )

    mock_db = AsyncMock()
    mock_db.__getitem__ = lambda self, key: mock_db._collection
    mock_db._collection = AsyncMock()
    mock_db._collection.find = lambda *args, **kwargs: mock_cursor

    with patch(
        "backend.api.routes.universities.get_database", return_value=mock_db
    ):
        response = await client.get("/universities")

    assert response.status_code == 200
    data = response.json()
    assert "universities" in data
    assert len(data["universities"]) == 2
    assert data["universities"][0]["_id"] == str(oid1)
    assert data["universities"][0]["name"] == "Technical University of Munich"
    assert data["universities"][1]["_id"] == str(oid2)
    assert data["universities"][1]["name"] == "IIT Bombay"


@pytest.mark.asyncio
async def test_universities_returns_empty_list_when_no_records(client):
    """GET /universities returns empty list when collection is empty."""
    mock_cursor = AsyncMock()
    mock_cursor.__aiter__ = lambda self: self
    mock_cursor.__anext__ = AsyncMock(side_effect=StopAsyncIteration)

    mock_db = AsyncMock()
    mock_db.__getitem__ = lambda self, key: mock_db._collection
    mock_db._collection = AsyncMock()
    mock_db._collection.find = lambda *args, **kwargs: mock_cursor

    with patch(
        "backend.api.routes.universities.get_database", return_value=mock_db
    ):
        response = await client.get("/universities")

    assert response.status_code == 200
    data = response.json()
    assert data == {"universities": []}
