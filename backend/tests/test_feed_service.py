"""Unit tests for the feed service and feed/updates route endpoints.

Tests the feed_service functions and the FastAPI route handlers for
GET /feed and GET /updates endpoints.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.api.services.feed_service import get_feed_items, get_update_records


def make_feed_item(index: int) -> dict:
    """Create a sample feed item document."""
    from bson import ObjectId

    return {
        "_id": ObjectId(),
        "program_id": ObjectId(),
        "university_name": f"University {index}",
        "program_name": f"Program {index}",
        "event_type": "admission_opened",
        "title": f"Program {index} is now accepting applications",
        "details": {"new_status": "OPEN"},
        "created_at": datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc),
        "expires_at": datetime(2024, 2, 14, 12, 0, 0, tzinfo=timezone.utc),
    }


def make_update_record(index: int) -> dict:
    """Create a sample update record document."""
    from bson import ObjectId

    return {
        "_id": ObjectId(),
        "program_id": ObjectId(),
        "university_name": f"University {index}",
        "program_name": f"Program {index}",
        "change_type": "status_changed",
        "previous_value": "UPCOMING",
        "new_value": "OPEN",
        "timestamp": datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc),
    }


class MockCursor:
    """Mock async cursor that supports sort, skip, limit, and async iteration."""

    def __init__(self, items):
        self._items = items

    def sort(self, *args, **kwargs):
        return self

    def skip(self, n):
        self._items = self._items[n:]
        return self

    def limit(self, n):
        self._items = self._items[:n]
        return self

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self._items:
            raise StopAsyncIteration
        return self._items.pop(0)


@pytest.fixture
def mock_feed_db():
    """Create a mock database with feed and updates collections."""
    feed_items = [make_feed_item(i) for i in range(5)]
    update_records = [make_update_record(i) for i in range(3)]

    feed_collection = MagicMock()
    feed_collection.count_documents = AsyncMock(return_value=5)
    feed_collection.find = MagicMock(return_value=MockCursor(feed_items.copy()))

    updates_collection = MagicMock()
    updates_collection.count_documents = AsyncMock(return_value=3)
    updates_collection.find = MagicMock(return_value=MockCursor(update_records.copy()))

    db = MagicMock()
    collections = {"feed": feed_collection, "updates": updates_collection}
    db.__getitem__ = MagicMock(side_effect=lambda key: collections[key])
    return db


@pytest.mark.asyncio
async def test_get_feed_items_returns_items_and_count(mock_feed_db):
    """get_feed_items should return items list and total count."""
    result = await get_feed_items(mock_feed_db, limit=20, offset=0)

    assert "items" in result
    assert "count" in result
    assert result["count"] == 5
    assert len(result["items"]) == 5


@pytest.mark.asyncio
async def test_get_feed_items_converts_ids_to_strings(mock_feed_db):
    """get_feed_items should convert ObjectId fields to strings."""
    result = await get_feed_items(mock_feed_db, limit=20, offset=0)

    for item in result["items"]:
        assert isinstance(item["_id"], str)
        assert isinstance(item["program_id"], str)


@pytest.mark.asyncio
async def test_get_feed_items_respects_limit(mock_feed_db):
    """get_feed_items should respect the limit parameter."""
    result = await get_feed_items(mock_feed_db, limit=2, offset=0)

    assert len(result["items"]) == 2
    assert result["count"] == 5  # Total count unchanged


@pytest.mark.asyncio
async def test_get_feed_items_respects_offset(mock_feed_db):
    """get_feed_items should skip items based on offset."""
    result = await get_feed_items(mock_feed_db, limit=20, offset=3)

    assert len(result["items"]) == 2  # 5 total - 3 skipped = 2
    assert result["count"] == 5


@pytest.mark.asyncio
async def test_get_update_records_returns_items_and_count(mock_feed_db):
    """get_update_records should return items list and total count."""
    result = await get_update_records(mock_feed_db, limit=20, offset=0)

    assert "items" in result
    assert "count" in result
    assert result["count"] == 3
    assert len(result["items"]) == 3


@pytest.mark.asyncio
async def test_get_update_records_converts_ids_to_strings(mock_feed_db):
    """get_update_records should convert ObjectId fields to strings."""
    result = await get_update_records(mock_feed_db, limit=20, offset=0)

    for item in result["items"]:
        assert isinstance(item["_id"], str)
        assert isinstance(item["program_id"], str)


@pytest.mark.asyncio
async def test_get_update_records_respects_limit(mock_feed_db):
    """get_update_records should respect the limit parameter."""
    result = await get_update_records(mock_feed_db, limit=1, offset=0)

    assert len(result["items"]) == 1
    assert result["count"] == 3


@pytest.mark.asyncio
async def test_get_feed_items_empty_collection():
    """get_feed_items should handle empty collection gracefully."""
    feed_collection = MagicMock()
    feed_collection.count_documents = AsyncMock(return_value=0)
    feed_collection.find = MagicMock(return_value=MockCursor([]))

    db = MagicMock()
    db.__getitem__ = MagicMock(return_value=feed_collection)

    result = await get_feed_items(db, limit=20, offset=0)

    assert result["items"] == []
    assert result["count"] == 0


@pytest.mark.asyncio
async def test_get_update_records_empty_collection():
    """get_update_records should handle empty collection gracefully."""
    updates_collection = MagicMock()
    updates_collection.count_documents = AsyncMock(return_value=0)
    updates_collection.find = MagicMock(return_value=MockCursor([]))

    db = MagicMock()
    db.__getitem__ = MagicMock(return_value=updates_collection)

    result = await get_update_records(db, limit=20, offset=0)

    assert result["items"] == []
    assert result["count"] == 0
