"""Tests for the program detail endpoint and service."""

from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

import pytest
from bson import ObjectId
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI

from backend.api.routes.programs import router
from backend.api.services.program_service import get_program_by_id


# --- Unit tests for program_service ---


@pytest.mark.asyncio
async def test_get_program_by_id_invalid_id():
    """Invalid ObjectId string returns None."""
    result = await get_program_by_id("not-a-valid-id")
    assert result is None


@pytest.mark.asyncio
async def test_get_program_by_id_empty_string():
    """Empty string returns None."""
    result = await get_program_by_id("")
    assert result is None


@pytest.mark.asyncio
async def test_get_program_by_id_not_found():
    """Valid ObjectId that doesn't exist in DB returns None."""
    fake_collection = MagicMock()
    fake_collection.find_one = AsyncMock(return_value=None)

    fake_db = MagicMock()
    fake_db.__getitem__ = MagicMock(return_value=fake_collection)

    with patch("backend.api.services.program_service.get_database", return_value=fake_db):
        result = await get_program_by_id(str(ObjectId()))
        assert result is None


@pytest.mark.asyncio
async def test_get_program_by_id_found():
    """Valid ObjectId that exists returns the document with string IDs."""
    program_oid = ObjectId()
    university_oid = ObjectId()

    fake_doc = {
        "_id": program_oid,
        "university_id": university_oid,
        "university_name": "TUM",
        "program_name": "M.Sc. Computer Science",
        "admission_status": "OPEN",
    }

    fake_collection = MagicMock()
    fake_collection.find_one = AsyncMock(return_value=fake_doc)

    fake_db = MagicMock()
    fake_db.__getitem__ = MagicMock(return_value=fake_collection)

    with patch("backend.api.services.program_service.get_database", return_value=fake_db):
        result = await get_program_by_id(str(program_oid))
        assert result is not None
        assert result["_id"] == str(program_oid)
        assert result["university_id"] == str(university_oid)
        assert result["university_name"] == "TUM"


# --- Integration tests for the route ---


def _create_test_app() -> FastAPI:
    """Create a minimal FastAPI app with the programs router."""
    app = FastAPI()
    app.include_router(router)
    return app


@pytest.mark.asyncio
async def test_get_program_endpoint_invalid_id():
    """GET /program/{id} with invalid ID returns 404."""
    app = _create_test_app()

    with patch("backend.api.routes.programs.get_program_by_id", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = None
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/program/invalid-id")
            assert response.status_code == 404
            assert response.json()["detail"] == "Program not found"


@pytest.mark.asyncio
async def test_get_program_endpoint_not_found():
    """GET /program/{id} with valid but non-existent ID returns 404."""
    app = _create_test_app()

    with patch("backend.api.routes.programs.get_program_by_id", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = None
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(f"/program/{str(ObjectId())}")
            assert response.status_code == 404
            assert response.json()["detail"] == "Program not found"


@pytest.mark.asyncio
async def test_get_program_endpoint_success():
    """GET /program/{id} with existing program returns 200 with full document."""
    app = _create_test_app()
    program_id = str(ObjectId())

    fake_program = {
        "_id": program_id,
        "university_id": str(ObjectId()),
        "university_name": "Technical University of Munich",
        "program_name": "M.Sc. Computer Science",
        "degree_type": "Masters",
        "department": "Informatics",
        "admission_status": "OPEN",
        "intake": "Winter 2025",
        "dates": {
            "application_open_date": "2024-11-01",
            "application_deadline": "2025-01-15",
            "decision_date": "2025-03-01",
        },
        "requirements": {
            "ielts_required": True,
            "ielts_score": 6.5,
            "toefl_required": True,
            "toefl_score": 88,
            "gre_required": False,
        },
        "finance": {
            "application_fee": {"amount": 0, "currency": "EUR"},
            "tuition_fee": {"amount": 300, "currency": "EUR"},
        },
        "links": {
            "program_page": "https://www.tum.de/en/studies/degree-programs/detail/computer-science",
            "admission_page": "https://www.tum.de/en/studies/application",
            "apply_link": "https://campus.tum.de/apply",
        },
        "content_hash": "a3f2b8c1",
        "source_url": "https://www.tum.de/en/studies/application",
        "last_checked_at": "2024-01-15T12:00:00",
        "last_updated_at": "2024-01-15T10:00:00",
        "created_at": "2024-01-15T10:00:00",
    }

    with patch("backend.api.routes.programs.get_program_by_id", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = fake_program
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(f"/program/{program_id}")
            assert response.status_code == 200
            data = response.json()
            assert data["_id"] == program_id
            assert data["university_name"] == "Technical University of Munich"
            assert data["program_name"] == "M.Sc. Computer Science"
            assert data["admission_status"] == "OPEN"
            assert data["dates"]["application_deadline"] == "2025-01-15"
            assert data["requirements"]["ielts_score"] == 6.5
            assert data["finance"]["tuition_fee"]["amount"] == 300
