"""Unit tests for backend.scraper.snapshot_storage module."""

import hashlib
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.scraper.snapshot_storage import get_latest_snapshot, store_snapshot


@pytest.fixture
def mock_db():
    """Create a mock Motor database with a snapshots collection."""
    db = MagicMock()
    db.snapshots = MagicMock()
    db.snapshots.find_one = AsyncMock(return_value=None)
    db.snapshots.insert_one = AsyncMock()
    return db


@pytest.mark.asyncio
async def test_store_snapshot_inserts_new_snapshot_when_no_prior(mock_db):
    """Should insert a new snapshot when no prior snapshot exists for the URL."""
    mock_db.snapshots.find_one = AsyncMock(return_value=None)
    mock_result = MagicMock()
    mock_result.inserted_id = "abc123"
    mock_db.snapshots.insert_one = AsyncMock(return_value=mock_result)

    result = await store_snapshot(
        url="https://example.com/admissions",
        raw_html="<html><body>Hello</body></html>",
        markdown="# Hello",
        db=mock_db,
    )

    assert result == "abc123"
    mock_db.snapshots.insert_one.assert_called_once()
    inserted_doc = mock_db.snapshots.insert_one.call_args[0][0]
    assert inserted_doc["url"] == "https://example.com/admissions"
    assert inserted_doc["raw_html"] == "<html><body>Hello</body></html>"
    assert inserted_doc["markdown"] == "# Hello"
    assert inserted_doc["content_hash"] == hashlib.sha256(
        "<html><body>Hello</body></html>".encode("utf-8")
    ).hexdigest()
    assert isinstance(inserted_doc["scraped_at"], datetime)


@pytest.mark.asyncio
async def test_store_snapshot_deduplicates_when_hash_matches(mock_db):
    """Should return None and skip insert when content hash matches latest snapshot."""
    html_content = "<html><body>Same content</body></html>"
    content_hash = hashlib.sha256(html_content.encode("utf-8")).hexdigest()

    mock_db.snapshots.find_one = AsyncMock(
        return_value={
            "url": "https://example.com/admissions",
            "content_hash": content_hash,
            "raw_html": html_content,
            "markdown": "# Same content",
            "scraped_at": datetime(2024, 1, 1, tzinfo=timezone.utc),
        }
    )

    result = await store_snapshot(
        url="https://example.com/admissions",
        raw_html=html_content,
        markdown="# Same content",
        db=mock_db,
    )

    assert result is None
    mock_db.snapshots.insert_one.assert_not_called()


@pytest.mark.asyncio
async def test_store_snapshot_inserts_when_hash_differs(mock_db):
    """Should insert a new snapshot when content hash differs from latest."""
    mock_db.snapshots.find_one = AsyncMock(
        return_value={
            "url": "https://example.com/admissions",
            "content_hash": "old_hash_value",
            "raw_html": "<html>Old content</html>",
            "markdown": "Old content",
            "scraped_at": datetime(2024, 1, 1, tzinfo=timezone.utc),
        }
    )
    mock_result = MagicMock()
    mock_result.inserted_id = "new_id_456"
    mock_db.snapshots.insert_one = AsyncMock(return_value=mock_result)

    result = await store_snapshot(
        url="https://example.com/admissions",
        raw_html="<html>New content</html>",
        markdown="New content",
        db=mock_db,
    )

    assert result == "new_id_456"
    mock_db.snapshots.insert_one.assert_called_once()


@pytest.mark.asyncio
async def test_store_snapshot_content_hash_is_sha256(mock_db):
    """Should compute content_hash as SHA-256 hex digest of raw_html."""
    mock_db.snapshots.find_one = AsyncMock(return_value=None)
    mock_result = MagicMock()
    mock_result.inserted_id = "id_789"
    mock_db.snapshots.insert_one = AsyncMock(return_value=mock_result)

    raw_html = "<html><body>Test content for hashing</body></html>"
    expected_hash = hashlib.sha256(raw_html.encode("utf-8")).hexdigest()

    await store_snapshot(
        url="https://example.com/test",
        raw_html=raw_html,
        markdown="Test content",
        db=mock_db,
    )

    inserted_doc = mock_db.snapshots.insert_one.call_args[0][0]
    assert inserted_doc["content_hash"] == expected_hash
    assert len(inserted_doc["content_hash"]) == 64


@pytest.mark.asyncio
async def test_store_snapshot_scraped_at_is_utc(mock_db):
    """Should set scraped_at to a UTC timestamp."""
    mock_db.snapshots.find_one = AsyncMock(return_value=None)
    mock_result = MagicMock()
    mock_result.inserted_id = "id_utc"
    mock_db.snapshots.insert_one = AsyncMock(return_value=mock_result)

    await store_snapshot(
        url="https://example.com/test",
        raw_html="<html>Content</html>",
        markdown="Content",
        db=mock_db,
    )

    inserted_doc = mock_db.snapshots.insert_one.call_args[0][0]
    assert inserted_doc["scraped_at"].tzinfo is not None


@pytest.mark.asyncio
async def test_get_latest_snapshot_returns_document(mock_db):
    """Should return the most recent snapshot document for a URL."""
    expected_doc = {
        "url": "https://example.com/admissions",
        "content_hash": "abc123hash",
        "raw_html": "<html>Content</html>",
        "markdown": "Content",
        "scraped_at": datetime(2024, 6, 15, tzinfo=timezone.utc),
    }
    mock_db.snapshots.find_one = AsyncMock(return_value=expected_doc)

    result = await get_latest_snapshot("https://example.com/admissions", mock_db)

    assert result == expected_doc
    mock_db.snapshots.find_one.assert_called_once_with(
        {"url": "https://example.com/admissions"},
        sort=[("scraped_at", -1)],
    )


@pytest.mark.asyncio
async def test_get_latest_snapshot_returns_none_when_no_snapshot(mock_db):
    """Should return None when no snapshot exists for the URL."""
    mock_db.snapshots.find_one = AsyncMock(return_value=None)

    result = await get_latest_snapshot("https://example.com/nonexistent", mock_db)

    assert result is None
