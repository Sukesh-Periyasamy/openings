"""Tests for the search service query builder and endpoint."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.api.services.search_service import build_search_query, search_programs


class TestBuildSearchQuery:
    """Tests for the build_search_query function."""

    def test_empty_query_returns_empty_dict(self):
        """No parameters produces an empty query."""
        query = build_search_query()
        assert query == {}

    def test_text_search_only(self):
        """Text query adds $text operator."""
        query = build_search_query(q="computer science")
        assert query == {"$text": {"$search": "computer science"}}

    def test_country_filter(self):
        """Country filter adds exact match condition."""
        query = build_search_query(country="Germany")
        assert query == {"country": "Germany"}

    def test_degree_filter(self):
        """Degree filter adds exact match on degree_type."""
        query = build_search_query(degree="Masters")
        assert query == {"degree_type": "Masters"}

    def test_ielts_max_filter(self):
        """IELTS max filter adds $lte condition."""
        query = build_search_query(ielts_max=6.5)
        assert query == {"requirements.ielts_score": {"$lte": 6.5}}

    def test_gre_required_filter_true(self):
        """GRE required filter with True value."""
        query = build_search_query(gre_required=True)
        assert query == {"requirements.gre_required": True}

    def test_gre_required_filter_false(self):
        """GRE required filter with False value."""
        query = build_search_query(gre_required=False)
        assert query == {"requirements.gre_required": False}

    def test_tuition_min_only(self):
        """Tuition min filter adds $gte condition."""
        query = build_search_query(tuition_min=1000)
        assert query == {"finance.tuition_fee.amount": {"$gte": 1000}}

    def test_tuition_max_only(self):
        """Tuition max filter adds $lte condition."""
        query = build_search_query(tuition_max=50000)
        assert query == {"finance.tuition_fee.amount": {"$lte": 50000}}

    def test_tuition_range(self):
        """Both tuition min and max create a range filter."""
        query = build_search_query(tuition_min=1000, tuition_max=50000)
        assert query == {
            "finance.tuition_fee.amount": {"$gte": 1000, "$lte": 50000}
        }

    def test_all_filters_combined(self):
        """All filters applied together as conjunction."""
        query = build_search_query(
            q="computer",
            country="Germany",
            degree="Masters",
            ielts_max=7.0,
            gre_required=False,
            tuition_min=0,
            tuition_max=5000,
        )
        assert query == {
            "$text": {"$search": "computer"},
            "country": "Germany",
            "degree_type": "Masters",
            "requirements.ielts_score": {"$lte": 7.0},
            "requirements.gre_required": False,
            "finance.tuition_fee.amount": {"$gte": 0, "$lte": 5000},
        }

    def test_text_search_with_country(self):
        """Text search combined with country filter."""
        query = build_search_query(q="engineering", country="India")
        assert query == {
            "$text": {"$search": "engineering"},
            "country": "India",
        }


class TestSearchPrograms:
    """Tests for the search_programs async function."""

    @pytest.mark.asyncio
    async def test_search_with_text_query(self):
        """Search with text query uses text score sorting."""
        mock_docs = [
            {"_id": "1", "program_name": "CS", "university_name": "TUM", "score": 1.5},
            {"_id": "2", "program_name": "AI", "university_name": "TUM", "score": 1.2},
        ]

        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=mock_docs)
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.max_time_ms = MagicMock(return_value=mock_cursor)

        mock_collection = MagicMock()
        mock_collection.find = MagicMock(return_value=mock_cursor)
        mock_collection.count_documents = AsyncMock(return_value=2)

        mock_db = MagicMock()
        mock_db.__getitem__ = MagicMock(return_value=mock_collection)

        result = await search_programs(q="computer", db=mock_db)

        assert result["count"] == 2
        assert len(result["results"]) == 2
        # Score should be removed from results
        for doc in result["results"]:
            assert "score" not in doc

        # Verify text search query was used
        mock_collection.find.assert_called_once()
        call_args = mock_collection.find.call_args
        assert "$text" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_search_without_text_query(self):
        """Search without text query uses default sorting."""
        mock_docs = [
            {"_id": "1", "program_name": "CS", "university_name": "TUM"},
        ]

        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=mock_docs)
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.max_time_ms = MagicMock(return_value=mock_cursor)

        mock_collection = MagicMock()
        mock_collection.find = MagicMock(return_value=mock_cursor)
        mock_collection.count_documents = AsyncMock(return_value=1)

        mock_db = MagicMock()
        mock_db.__getitem__ = MagicMock(return_value=mock_collection)

        result = await search_programs(country="Germany", db=mock_db)

        assert result["count"] == 1
        assert len(result["results"]) == 1

        # Verify filter query was used (no $text)
        call_args = mock_collection.find.call_args
        assert "$text" not in call_args[0][0]
        assert call_args[0][0]["country"] == "Germany"

    @pytest.mark.asyncio
    async def test_search_with_timeout(self):
        """Search applies max_time_ms=2000 to cursor."""
        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.max_time_ms = MagicMock(return_value=mock_cursor)

        mock_collection = MagicMock()
        mock_collection.find = MagicMock(return_value=mock_cursor)
        mock_collection.count_documents = AsyncMock(return_value=0)

        mock_db = MagicMock()
        mock_db.__getitem__ = MagicMock(return_value=mock_collection)

        await search_programs(q="test", db=mock_db)

        # Verify max_time_ms was called with 2000
        mock_cursor.max_time_ms.assert_called_once_with(2000)

    @pytest.mark.asyncio
    async def test_search_empty_results(self):
        """Search with no matches returns empty results and count 0."""
        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.max_time_ms = MagicMock(return_value=mock_cursor)

        mock_collection = MagicMock()
        mock_collection.find = MagicMock(return_value=mock_cursor)
        mock_collection.count_documents = AsyncMock(return_value=0)

        mock_db = MagicMock()
        mock_db.__getitem__ = MagicMock(return_value=mock_collection)

        result = await search_programs(q="nonexistent", db=mock_db)

        assert result["count"] == 0
        assert result["results"] == []
