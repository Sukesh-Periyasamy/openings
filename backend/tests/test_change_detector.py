"""Unit tests for backend.scraper.change_detector module."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.scraper.change_detector import has_content_changed


@pytest.fixture
def mock_db():
    """Create a mock Motor database with a programs collection."""
    db = MagicMock()
    collection = AsyncMock()
    db.__getitem__ = MagicMock(return_value=collection)
    return db


@pytest.mark.asyncio
async def test_returns_true_when_no_existing_document(mock_db):
    """First scrape of a URL should return True (trigger extraction)."""
    mock_db["programs"].find_one.return_value = None

    result = await has_content_changed("https://example.com/admissions", "abc123", mock_db)

    assert result is True


@pytest.mark.asyncio
async def test_returns_false_when_hash_matches(mock_db):
    """Unchanged content (same hash) should return False."""
    stored_hash = "a1b2c3d4e5f6"
    mock_db["programs"].find_one.return_value = {"content_hash": stored_hash}

    result = await has_content_changed("https://example.com/admissions", stored_hash, mock_db)

    assert result is False


@pytest.mark.asyncio
async def test_updates_timestamp_when_hash_matches(mock_db):
    """When hash matches, last_checked_at should be updated."""
    stored_hash = "a1b2c3d4e5f6"
    mock_db["programs"].find_one.return_value = {"content_hash": stored_hash}

    await has_content_changed("https://example.com/admissions", stored_hash, mock_db)

    mock_db["programs"].update_many.assert_called_once()
    call_args = mock_db["programs"].update_many.call_args
    assert call_args[0][0] == {"source_url": "https://example.com/admissions"}
    assert "last_checked_at" in call_args[0][1]["$set"]


@pytest.mark.asyncio
async def test_returns_true_when_hash_differs(mock_db):
    """Changed content (different hash) should return True."""
    mock_db["programs"].find_one.return_value = {"content_hash": "old_hash_value"}

    result = await has_content_changed("https://example.com/admissions", "new_hash_value", mock_db)

    assert result is True


@pytest.mark.asyncio
async def test_does_not_update_timestamp_when_hash_differs(mock_db):
    """When hash differs, no timestamp update should occur."""
    mock_db["programs"].find_one.return_value = {"content_hash": "old_hash_value"}

    await has_content_changed("https://example.com/admissions", "new_hash_value", mock_db)

    mock_db["programs"].update_many.assert_not_called()
