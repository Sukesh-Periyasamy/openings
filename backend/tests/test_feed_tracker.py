"""Unit tests for the feed tracker module.

Tests the track_changes function for detecting admission status changes
and deadline changes, and verifying correct UpdateRecord and FeedItem creation.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.scraper.feed_tracker import track_changes


@pytest.fixture
def mock_db():
    """Create a mock Motor database with updates and feed collections."""
    updates_collection = AsyncMock()
    updates_collection.insert_one = AsyncMock()
    feed_collection = AsyncMock()
    feed_collection.insert_one = AsyncMock()

    db = MagicMock()
    collections = {"updates": updates_collection, "feed": feed_collection}
    db.__getitem__ = MagicMock(side_effect=lambda key: collections[key])
    return db


def make_program_record(
    program_id="prog123",
    university_name="Technical University of Munich",
    program_name="M.Sc. Computer Science",
    admission_status="OPEN",
    application_deadline="2025-01-15",
):
    """Helper to create a program record dict."""
    return {
        "_id": program_id,
        "university_id": "uni456",
        "university_name": university_name,
        "program_name": program_name,
        "admission_status": admission_status,
        "dates": {
            "application_open_date": "2024-11-01",
            "application_deadline": application_deadline,
            "decision_date": "2025-03-01",
        },
        "requirements": {},
        "finance": {},
        "links": {},
    }


@pytest.mark.asyncio
async def test_track_changes_returns_empty_when_old_record_is_none(mock_db):
    """When old_record is None (first scrape), no changes should be tracked."""
    new_record = make_program_record()
    result = await track_changes(None, new_record, mock_db)

    assert result == []
    mock_db["updates"].insert_one.assert_not_called()
    mock_db["feed"].insert_one.assert_not_called()


@pytest.mark.asyncio
async def test_track_changes_no_changes_when_records_identical(mock_db):
    """When old and new records are identical, no updates should be created."""
    old_record = make_program_record()
    new_record = make_program_record()
    result = await track_changes(old_record, new_record, mock_db)

    assert result == []
    mock_db["updates"].insert_one.assert_not_called()
    mock_db["feed"].insert_one.assert_not_called()


@pytest.mark.asyncio
async def test_track_changes_detects_status_change(mock_db):
    """Status change should create an UpdateRecord with change_type 'status_changed'."""
    old_record = make_program_record(admission_status="UPCOMING")
    new_record = make_program_record(admission_status="CLOSED")
    result = await track_changes(old_record, new_record, mock_db)

    assert len(result) == 1
    update = result[0]
    assert update["change_type"] == "status_changed"
    assert update["previous_value"] == "UPCOMING"
    assert update["new_value"] == "CLOSED"
    assert update["program_id"] == "prog123"
    assert update["university_name"] == "Technical University of Munich"
    assert update["program_name"] == "M.Sc. Computer Science"
    assert "timestamp" in update

    mock_db["updates"].insert_one.assert_called_once()
    # No feed item for non-OPEN status change
    mock_db["feed"].insert_one.assert_not_called()


@pytest.mark.asyncio
async def test_track_changes_creates_feed_item_on_status_open(mock_db):
    """When status changes to OPEN, both UpdateRecord and FeedItem should be created."""
    old_record = make_program_record(admission_status="UPCOMING")
    new_record = make_program_record(admission_status="OPEN")
    result = await track_changes(old_record, new_record, mock_db)

    assert len(result) == 1
    assert result[0]["change_type"] == "status_changed"
    assert result[0]["new_value"] == "OPEN"

    mock_db["updates"].insert_one.assert_called_once()
    mock_db["feed"].insert_one.assert_called_once()

    feed_call_args = mock_db["feed"].insert_one.call_args[0][0]
    assert feed_call_args["event_type"] == "admission_opened"
    assert feed_call_args["program_id"] == "prog123"
    assert "is now accepting applications" in feed_call_args["title"]
    assert feed_call_args["details"]["new_status"] == "OPEN"
    assert feed_call_args["details"]["previous_status"] == "UPCOMING"
    # expires_at should be 30 days from created_at
    assert feed_call_args["expires_at"] - feed_call_args["created_at"] == timedelta(days=30)


@pytest.mark.asyncio
async def test_track_changes_detects_deadline_change(mock_db):
    """Deadline change should create UpdateRecord and FeedItem."""
    old_record = make_program_record(application_deadline="2025-01-15")
    new_record = make_program_record(application_deadline="2025-02-15")
    result = await track_changes(old_record, new_record, mock_db)

    assert len(result) == 1
    update = result[0]
    assert update["change_type"] == "deadline_changed"
    assert update["previous_value"] == "2025-01-15"
    assert update["new_value"] == "2025-02-15"

    mock_db["updates"].insert_one.assert_called_once()
    mock_db["feed"].insert_one.assert_called_once()

    feed_call_args = mock_db["feed"].insert_one.call_args[0][0]
    assert feed_call_args["event_type"] == "deadline_changed"
    assert feed_call_args["details"]["old_deadline"] == "2025-01-15"
    assert feed_call_args["details"]["new_deadline"] == "2025-02-15"
    assert feed_call_args["expires_at"] - feed_call_args["created_at"] == timedelta(days=30)


@pytest.mark.asyncio
async def test_track_changes_both_status_and_deadline_change(mock_db):
    """When both status and deadline change, two UpdateRecords should be created."""
    old_record = make_program_record(
        admission_status="UPCOMING", application_deadline="2025-01-15"
    )
    new_record = make_program_record(
        admission_status="OPEN", application_deadline="2025-02-15"
    )
    result = await track_changes(old_record, new_record, mock_db)

    assert len(result) == 2
    change_types = [r["change_type"] for r in result]
    assert "status_changed" in change_types
    assert "deadline_changed" in change_types

    # Two updates inserted
    assert mock_db["updates"].insert_one.call_count == 2
    # Two feed items: one for admission_opened, one for deadline_changed
    assert mock_db["feed"].insert_one.call_count == 2


@pytest.mark.asyncio
async def test_track_changes_no_feed_for_non_open_status(mock_db):
    """Status change to CLOSED should create UpdateRecord but no FeedItem."""
    old_record = make_program_record(admission_status="OPEN")
    new_record = make_program_record(admission_status="CLOSED")
    result = await track_changes(old_record, new_record, mock_db)

    assert len(result) == 1
    assert result[0]["new_value"] == "CLOSED"
    mock_db["updates"].insert_one.assert_called_once()
    mock_db["feed"].insert_one.assert_not_called()


@pytest.mark.asyncio
async def test_track_changes_ignores_none_deadline(mock_db):
    """When old or new deadline is None, no deadline change should be tracked."""
    old_record = make_program_record()
    old_record["dates"]["application_deadline"] = None
    new_record = make_program_record(application_deadline="2025-02-15")
    result = await track_changes(old_record, new_record, mock_db)

    # No deadline change tracked since old was None
    assert result == []
    mock_db["updates"].insert_one.assert_not_called()
    mock_db["feed"].insert_one.assert_not_called()


@pytest.mark.asyncio
async def test_track_changes_ignores_none_status(mock_db):
    """When old or new status is None, no status change should be tracked."""
    old_record = make_program_record()
    old_record["admission_status"] = None
    new_record = make_program_record(admission_status="OPEN")
    result = await track_changes(old_record, new_record, mock_db)

    assert result == []
    mock_db["updates"].insert_one.assert_not_called()
    mock_db["feed"].insert_one.assert_not_called()
