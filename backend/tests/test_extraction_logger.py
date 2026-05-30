"""Unit tests for the extraction logger module.

Tests the log_extraction function for recording LLM extraction attempts
to the extraction_logs collection, covering both success and failure cases.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from bson import ObjectId

from backend.scraper.extraction_logger import log_extraction


@pytest.fixture
def mock_db():
    """Create a mock Motor database with extraction_logs collection."""
    inserted_id = ObjectId()
    insert_result = MagicMock()
    insert_result.inserted_id = inserted_id

    extraction_logs = AsyncMock()
    extraction_logs.insert_one = AsyncMock(return_value=insert_result)

    db = MagicMock()
    collections = {"extraction_logs": extraction_logs}
    db.__getitem__ = MagicMock(side_effect=lambda key: collections[key])
    return db, inserted_id


@pytest.mark.asyncio
async def test_log_extraction_success(mock_db):
    """Successful extraction should log with response and no error."""
    db, inserted_id = mock_db

    result = await log_extraction(
        url="https://example.com/admissions",
        prompt="Extract admission data from...",
        response='{"ielts_score": 6.5}',
        error=None,
        error_type=None,
        execution_time_ms=1500.0,
        extraction_version="v1.0",
        db=db,
    )

    assert result == str(inserted_id)
    db["extraction_logs"].insert_one.assert_called_once()

    doc = db["extraction_logs"].insert_one.call_args[0][0]
    assert doc["url"] == "https://example.com/admissions"
    assert doc["prompt"] == "Extract admission data from..."
    assert doc["response"] == '{"ielts_score": 6.5}'
    assert doc["error"] is None
    assert doc["error_type"] is None
    assert doc["execution_time_ms"] == 1500.0
    assert doc["extraction_version"] == "v1.0"
    assert isinstance(doc["timestamp"], datetime)


@pytest.mark.asyncio
async def test_log_extraction_failure(mock_db):
    """Failed extraction should log with error details and no response."""
    db, inserted_id = mock_db

    result = await log_extraction(
        url="https://example.com/programs",
        prompt="Extract program details...",
        response=None,
        error="Connection timed out after 30s",
        error_type="timeout",
        execution_time_ms=30000.0,
        extraction_version="v1.0",
        db=db,
    )

    assert result == str(inserted_id)
    db["extraction_logs"].insert_one.assert_called_once()

    doc = db["extraction_logs"].insert_one.call_args[0][0]
    assert doc["url"] == "https://example.com/programs"
    assert doc["prompt"] == "Extract program details..."
    assert doc["response"] is None
    assert doc["error"] == "Connection timed out after 30s"
    assert doc["error_type"] == "timeout"
    assert doc["execution_time_ms"] == 30000.0
    assert doc["extraction_version"] == "v1.0"
    assert isinstance(doc["timestamp"], datetime)


@pytest.mark.asyncio
async def test_log_extraction_parse_error(mock_db):
    """Parse error should log with both response and error."""
    db, inserted_id = mock_db

    result = await log_extraction(
        url="https://example.com/grad",
        prompt="Extract fields...",
        response="invalid json {{{",
        error="Failed to parse LLM response as JSON",
        error_type="parse_error",
        execution_time_ms=2000.0,
        extraction_version="v1.0",
        db=db,
    )

    assert result == str(inserted_id)

    doc = db["extraction_logs"].insert_one.call_args[0][0]
    assert doc["response"] == "invalid json {{{"
    assert doc["error"] == "Failed to parse LLM response as JSON"
    assert doc["error_type"] == "parse_error"


@pytest.mark.asyncio
async def test_log_extraction_returns_id_as_string(mock_db):
    """Return value should be the inserted _id as a string."""
    db, inserted_id = mock_db

    result = await log_extraction(
        url="https://example.com",
        prompt="test",
        response=None,
        error=None,
        error_type=None,
        execution_time_ms=100.0,
        extraction_version="v1.0",
        db=db,
    )

    assert isinstance(result, str)
    assert result == str(inserted_id)


@pytest.mark.asyncio
async def test_log_extraction_timestamp_is_utc(mock_db):
    """Timestamp should be a UTC datetime."""
    db, _ = mock_db

    await log_extraction(
        url="https://example.com",
        prompt="test",
        response="{}",
        error=None,
        error_type=None,
        execution_time_ms=50.0,
        extraction_version="v1.0",
        db=db,
    )

    doc = db["extraction_logs"].insert_one.call_args[0][0]
    assert doc["timestamp"].tzinfo == timezone.utc


@pytest.mark.asyncio
async def test_log_extraction_always_inserts(mock_db):
    """Document should always be inserted regardless of success or failure."""
    db, _ = mock_db

    # Success case
    await log_extraction(
        url="https://example.com",
        prompt="p1",
        response="{}",
        error=None,
        error_type=None,
        execution_time_ms=100.0,
        extraction_version="v1.0",
        db=db,
    )
    assert db["extraction_logs"].insert_one.call_count == 1

    # Failure case
    await log_extraction(
        url="https://example.com",
        prompt="p2",
        response=None,
        error="api_error",
        error_type="api_error",
        execution_time_ms=200.0,
        extraction_version="v1.0",
        db=db,
    )
    assert db["extraction_logs"].insert_one.call_count == 2
