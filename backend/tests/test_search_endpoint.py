"""Tests for the search API endpoint."""

import pytest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport
from pymongo.errors import ExecutionTimeout

from backend.api.routes.search import router

app = FastAPI()
app.include_router(router)


class TestSearchEndpoint:
    """Tests for GET /search endpoint."""

    @pytest.mark.asyncio
    async def test_search_with_query(self):
        """GET /search?q=computer returns results."""
        mock_result = {
            "results": [
                {"_id": "1", "program_name": "Computer Science", "university_name": "TUM"}
            ],
            "count": 1,
        }

        with patch(
            "backend.api.routes.search.search_programs",
            new_callable=AsyncMock,
            return_value=mock_result,
        ) as mock_search:
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/search", params={"q": "computer"})

            assert response.status_code == 200
            data = response.json()
            assert data["count"] == 1
            assert len(data["results"]) == 1
            mock_search.assert_called_once_with(
                q="computer",
                country=None,
                degree=None,
                ielts_max=None,
                gre_required=None,
                tuition_min=None,
                tuition_max=None,
            )

    @pytest.mark.asyncio
    async def test_search_with_all_filters(self):
        """GET /search with all filter parameters."""
        mock_result = {"results": [], "count": 0}

        with patch(
            "backend.api.routes.search.search_programs",
            new_callable=AsyncMock,
            return_value=mock_result,
        ) as mock_search:
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get(
                    "/search",
                    params={
                        "q": "engineering",
                        "country": "Germany",
                        "degree": "Masters",
                        "ielts_max": 7.0,
                        "gre_required": False,
                        "tuition_min": 0,
                        "tuition_max": 5000,
                    },
                )

            assert response.status_code == 200
            mock_search.assert_called_once_with(
                q="engineering",
                country="Germany",
                degree="Masters",
                ielts_max=7.0,
                gre_required=False,
                tuition_min=0.0,
                tuition_max=5000.0,
            )

    @pytest.mark.asyncio
    async def test_search_no_params(self):
        """GET /search with no parameters returns all programs."""
        mock_result = {"results": [], "count": 0}

        with patch(
            "backend.api.routes.search.search_programs",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/search")

            assert response.status_code == 200
            data = response.json()
            assert data["count"] == 0
            assert data["results"] == []

    @pytest.mark.asyncio
    async def test_search_timeout_returns_504(self):
        """GET /search returns 504 when query times out."""
        with patch(
            "backend.api.routes.search.search_programs",
            new_callable=AsyncMock,
            side_effect=ExecutionTimeout("query timed out"),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/search", params={"q": "test"})

            assert response.status_code == 504
            data = response.json()
            assert "timed out" in data["detail"].lower()

    @pytest.mark.asyncio
    async def test_search_empty_results(self):
        """GET /search returns empty results with count 0 when no matches."""
        mock_result = {"results": [], "count": 0}

        with patch(
            "backend.api.routes.search.search_programs",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/search", params={"q": "nonexistent"})

            assert response.status_code == 200
            data = response.json()
            assert data["count"] == 0
            assert data["results"] == []
