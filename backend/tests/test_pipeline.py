"""Unit tests for the scraping pipeline orchestrator."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.scraper.pipeline import (
    DEFAULT_EXTRACTION_VERSION,
    PipelineResult,
    compute_overall_confidence,
    run_pipeline,
)


@pytest.fixture
def seed_file(tmp_path):
    """Create a temporary seed file with test university data."""
    universities = [
        {
            "name": "Test University",
            "short_name": "TU",
            "country": "Germany",
            "city": "Berlin",
            "website": "https://www.test-uni.de",
            "admission_urls": ["https://www.test-uni.de/admissions"],
        }
    ]
    seed_path = tmp_path / "universities.json"
    seed_path.write_text(json.dumps(universities), encoding="utf-8")
    return str(seed_path)


@pytest.fixture
def multi_university_seed_file(tmp_path):
    """Create a seed file with multiple universities."""
    universities = [
        {
            "name": "University A",
            "short_name": "UA",
            "country": "Germany",
            "city": "Munich",
            "website": "https://www.uni-a.de",
            "admission_urls": ["https://www.uni-a.de/admissions"],
        },
        {
            "name": "University B",
            "short_name": "UB",
            "country": "UK",
            "city": "London",
            "website": "https://www.uni-b.ac.uk",
            "admission_urls": [
                "https://www.uni-b.ac.uk/masters",
                "https://www.uni-b.ac.uk/phd",
            ],
        },
    ]
    seed_path = tmp_path / "universities.json"
    seed_path.write_text(json.dumps(universities), encoding="utf-8")
    return str(seed_path)


@pytest.mark.asyncio
async def test_pipeline_result_dataclass():
    """Test PipelineResult default values."""
    result = PipelineResult()
    assert result.success_count == 0
    assert result.failure_count == 0
    assert result.errors == []


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
async def test_pipeline_invalid_seed_file(mock_get_db):
    """Test pipeline handles missing seed file gracefully."""
    mock_get_db.return_value = MagicMock()
    result = await run_pipeline("/nonexistent/path/universities.json")
    assert result.failure_count == 1
    assert result.success_count == 0
    assert len(result.errors) == 1
    assert "Failed to load seed file" in result.errors[0]["error"]


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
async def test_pipeline_invalid_json_seed_file(mock_get_db, tmp_path):
    """Test pipeline handles malformed JSON seed file."""
    mock_get_db.return_value = MagicMock()
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("not valid json {{{", encoding="utf-8")
    result = await run_pipeline(str(bad_file))
    assert result.failure_count == 1
    assert result.success_count == 0


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
@patch("backend.scraper.pipeline.fetch_page")
@patch("backend.scraper.pipeline.store_snapshot")
@patch("backend.scraper.pipeline.convert_to_markdown")
@patch("backend.scraper.pipeline.extract_with_llm")
async def test_pipeline_successful_extraction(
    mock_extract_llm,
    mock_convert_md,
    mock_store_snapshot,
    mock_fetch,
    mock_get_db,
    seed_file,
):
    """Test pipeline successfully processes a URL through all stages."""
    # Setup mocks
    mock_db = MagicMock()
    mock_get_db.return_value = mock_db

    # Mock programs collection
    mock_programs = AsyncMock()
    mock_programs.find_one = AsyncMock(return_value=None)
    mock_programs.insert_one = AsyncMock(
        return_value=MagicMock(inserted_id="test_id")
    )

    # Mock universities collection
    mock_universities = AsyncMock()
    mock_universities.find_one = AsyncMock(return_value=None)

    mock_db.__getitem__ = MagicMock(
        side_effect=lambda key: {
            "programs": mock_programs,
            "universities": mock_universities,
        }[key]
    )

    mock_fetch.return_value = "<html><body><p>M.Sc. Computer Science</p></body></html>"
    mock_store_snapshot.return_value = "snapshot_id_123"
    mock_convert_md.return_value = "# M.Sc. Computer Science\n\nApplications open."
    mock_extract_llm.return_value = {
        "program_name": {"value": "M.Sc. Computer Science", "source_text": "M.Sc. Computer Science", "confidence": 0.95},
        "degree_type": {"value": "Masters", "source_text": "M.Sc.", "confidence": 0.9},
        "admission_status": {"value": "OPEN", "source_text": "Applications open", "confidence": 0.85},
    }

    result = await run_pipeline(seed_file)

    assert result.success_count == 1
    assert result.failure_count == 0
    assert result.errors == []
    mock_fetch.assert_called_once_with("https://www.test-uni.de/admissions")
    mock_store_snapshot.assert_called_once()
    mock_convert_md.assert_called()
    mock_extract_llm.assert_called_once()


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
@patch("backend.scraper.pipeline.fetch_page")
async def test_pipeline_handles_fetch_error(
    mock_fetch,
    mock_get_db,
    seed_file,
):
    """Test pipeline handles fetch errors gracefully and records stage."""
    from backend.scraper.fetcher import FetchError

    mock_db = MagicMock()
    mock_get_db.return_value = mock_db

    mock_fetch.side_effect = FetchError("Timeout")

    result = await run_pipeline(seed_file)

    assert result.failure_count == 1
    assert result.success_count == 0
    assert len(result.errors) == 1
    assert result.errors[0]["stage"] == "fetch"
    assert "Test University" in result.errors[0]["university"]


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
@patch("backend.scraper.pipeline.fetch_page")
@patch("backend.scraper.pipeline.store_snapshot")
async def test_pipeline_handles_snapshot_storage_error(
    mock_store_snapshot,
    mock_fetch,
    mock_get_db,
    seed_file,
):
    """Test pipeline handles snapshot storage errors and skips subsequent stages."""
    mock_db = MagicMock()
    mock_get_db.return_value = mock_db

    mock_fetch.return_value = "<html><body><p>Content</p></body></html>"
    mock_store_snapshot.side_effect = Exception("MongoDB write failure")

    result = await run_pipeline(seed_file)

    assert result.failure_count == 1
    assert result.success_count == 0
    assert result.errors[0]["stage"] == "snapshot_storage"


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
@patch("backend.scraper.pipeline.fetch_page")
@patch("backend.scraper.pipeline.store_snapshot")
@patch("backend.scraper.pipeline.convert_to_markdown")
async def test_pipeline_handles_empty_markdown(
    mock_convert_md,
    mock_store_snapshot,
    mock_fetch,
    mock_get_db,
    seed_file,
):
    """Test pipeline handles empty markdown conversion result."""
    mock_db = MagicMock()
    mock_get_db.return_value = mock_db

    mock_fetch.return_value = "<html><body></body></html>"
    mock_store_snapshot.return_value = "snapshot_id"
    mock_convert_md.return_value = ""

    result = await run_pipeline(seed_file)

    assert result.failure_count == 1
    assert result.success_count == 0
    assert result.errors[0]["stage"] == "markdown_conversion"


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
@patch("backend.scraper.pipeline.fetch_page")
@patch("backend.scraper.pipeline.store_snapshot")
@patch("backend.scraper.pipeline.convert_to_markdown")
@patch("backend.scraper.pipeline.extract_with_llm")
async def test_pipeline_handles_llm_extraction_error(
    mock_extract_llm,
    mock_convert_md,
    mock_store_snapshot,
    mock_fetch,
    mock_get_db,
    seed_file,
):
    """Test pipeline handles LLM extraction failure."""
    from backend.scraper.extractor_llm import ExtractionError

    mock_db = MagicMock()
    mock_get_db.return_value = mock_db

    mock_fetch.return_value = "<html><body><p>Content</p></body></html>"
    mock_store_snapshot.return_value = "snapshot_id"
    mock_convert_md.return_value = "# Some content"
    mock_extract_llm.side_effect = ExtractionError("LLM API timeout")

    result = await run_pipeline(seed_file)

    assert result.failure_count == 1
    assert result.success_count == 0
    assert result.errors[0]["stage"] == "llm_extraction"


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
@patch("backend.scraper.pipeline.fetch_page")
@patch("backend.scraper.pipeline.store_snapshot")
@patch("backend.scraper.pipeline.convert_to_markdown")
@patch("backend.scraper.pipeline.extract_with_llm")
async def test_pipeline_multiple_universities(
    mock_extract_llm,
    mock_convert_md,
    mock_store_snapshot,
    mock_fetch,
    mock_get_db,
    multi_university_seed_file,
):
    """Test pipeline processes multiple universities and URLs."""
    mock_db = MagicMock()
    mock_get_db.return_value = mock_db

    mock_programs = AsyncMock()
    mock_programs.find_one = AsyncMock(return_value=None)
    mock_programs.insert_one = AsyncMock(
        return_value=MagicMock(inserted_id="test_id")
    )

    mock_universities = AsyncMock()
    mock_universities.find_one = AsyncMock(return_value=None)

    mock_db.__getitem__ = MagicMock(
        side_effect=lambda key: {
            "programs": mock_programs,
            "universities": mock_universities,
        }[key]
    )

    mock_fetch.return_value = "<html><body><p>M.Sc. Computer Science</p></body></html>"
    mock_store_snapshot.return_value = "snapshot_id"
    mock_convert_md.return_value = "# M.Sc. Computer Science"
    mock_extract_llm.return_value = {
        "program_name": {"value": "M.Sc. Computer Science", "source_text": "M.Sc. Computer Science", "confidence": 0.9},
        "admission_status": {"value": "OPEN", "source_text": "open", "confidence": 0.8},
    }

    result = await run_pipeline(multi_university_seed_file)

    # 3 URLs total (1 from University A, 2 from University B)
    assert result.success_count == 3
    assert result.failure_count == 0
    assert mock_fetch.call_count == 3


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
@patch("backend.scraper.pipeline.fetch_page")
@patch("backend.scraper.pipeline.store_snapshot")
@patch("backend.scraper.pipeline.convert_to_markdown")
@patch("backend.scraper.pipeline.extract_with_llm")
async def test_pipeline_continues_after_one_failure(
    mock_extract_llm,
    mock_convert_md,
    mock_store_snapshot,
    mock_fetch,
    mock_get_db,
    multi_university_seed_file,
):
    """Test pipeline continues processing after one URL fails."""
    from backend.scraper.fetcher import FetchError

    mock_db = MagicMock()
    mock_get_db.return_value = mock_db

    mock_programs = AsyncMock()
    mock_programs.find_one = AsyncMock(return_value=None)
    mock_programs.insert_one = AsyncMock(
        return_value=MagicMock(inserted_id="test_id")
    )

    mock_universities = AsyncMock()
    mock_universities.find_one = AsyncMock(return_value=None)

    mock_db.__getitem__ = MagicMock(
        side_effect=lambda key: {
            "programs": mock_programs,
            "universities": mock_universities,
        }[key]
    )

    # First URL fails, rest succeed
    mock_fetch.side_effect = [
        FetchError("Timeout"),
        "<html><body><p>M.Sc. Data Science</p></body></html>",
        "<html><body><p>M.Sc. AI</p></body></html>",
    ]
    mock_store_snapshot.return_value = "snapshot_id"
    mock_convert_md.return_value = "# Program content"
    mock_extract_llm.return_value = {
        "program_name": {"value": "M.Sc. Data Science", "source_text": "M.Sc. Data Science", "confidence": 0.9},
    }

    result = await run_pipeline(multi_university_seed_file)

    assert result.failure_count == 1
    assert result.success_count == 2


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
@patch("backend.scraper.pipeline.fetch_page")
@patch("backend.scraper.pipeline.store_snapshot")
@patch("backend.scraper.pipeline.convert_to_markdown")
@patch("backend.scraper.pipeline.extract_with_llm")
async def test_pipeline_stores_extraction_version(
    mock_extract_llm,
    mock_convert_md,
    mock_store_snapshot,
    mock_fetch,
    mock_get_db,
    seed_file,
):
    """Test pipeline stores extraction_version on each program record."""
    mock_db = MagicMock()
    mock_get_db.return_value = mock_db

    mock_programs = AsyncMock()
    mock_programs.find_one = AsyncMock(return_value=None)
    mock_programs.insert_one = AsyncMock(
        return_value=MagicMock(inserted_id="test_id")
    )

    mock_universities = AsyncMock()
    mock_universities.find_one = AsyncMock(return_value=None)

    mock_db.__getitem__ = MagicMock(
        side_effect=lambda key: {
            "programs": mock_programs,
            "universities": mock_universities,
        }[key]
    )

    mock_fetch.return_value = "<html><body><p>Content</p></body></html>"
    mock_store_snapshot.return_value = "snapshot_id"
    mock_convert_md.return_value = "# Content"
    mock_extract_llm.return_value = {
        "program_name": {"value": "Test Program", "source_text": "Test", "confidence": 0.9},
    }

    result = await run_pipeline(seed_file, extraction_version="v2.0")

    assert result.success_count == 1
    # Verify the document passed to insert_one contains extraction_version
    insert_call = mock_programs.insert_one.call_args
    document = insert_call[0][0]
    assert document["extraction_version"] == "v2.0"


@pytest.mark.asyncio
@patch("backend.scraper.pipeline.get_database")
@patch("backend.scraper.pipeline.fetch_page")
@patch("backend.scraper.pipeline.store_snapshot")
@patch("backend.scraper.pipeline.convert_to_markdown")
@patch("backend.scraper.pipeline.extract_with_llm")
async def test_pipeline_computes_overall_confidence(
    mock_extract_llm,
    mock_convert_md,
    mock_store_snapshot,
    mock_fetch,
    mock_get_db,
    seed_file,
):
    """Test pipeline computes and stores overall_confidence from source evidence."""
    mock_db = MagicMock()
    mock_get_db.return_value = mock_db

    mock_programs = AsyncMock()
    mock_programs.find_one = AsyncMock(return_value=None)
    mock_programs.insert_one = AsyncMock(
        return_value=MagicMock(inserted_id="test_id")
    )

    mock_universities = AsyncMock()
    mock_universities.find_one = AsyncMock(return_value=None)

    mock_db.__getitem__ = MagicMock(
        side_effect=lambda key: {
            "programs": mock_programs,
            "universities": mock_universities,
        }[key]
    )

    mock_fetch.return_value = "<html><body><p>Content</p></body></html>"
    mock_store_snapshot.return_value = "snapshot_id"
    mock_convert_md.return_value = "# Content"
    mock_extract_llm.return_value = {
        "program_name": {"value": "Test", "source_text": "Test", "confidence": 0.9},
        "degree_type": {"value": "Masters", "source_text": "M.Sc.", "confidence": 0.8},
        "admission_status": {"value": "OPEN", "source_text": "open", "confidence": 0.7},
    }

    result = await run_pipeline(seed_file)

    assert result.success_count == 1
    insert_call = mock_programs.insert_one.call_args
    document = insert_call[0][0]
    # Mean of 0.9, 0.8, 0.7 = 0.8
    assert abs(document["overall_confidence"] - 0.8) < 0.01


def test_compute_overall_confidence_basic():
    """Test compute_overall_confidence with simple source evidence."""
    extracted = {
        "program_name": {"value": "Test", "source_text": "Test", "confidence": 0.9},
        "degree_type": {"value": "Masters", "source_text": "M.Sc.", "confidence": 0.8},
    }
    result = compute_overall_confidence(extracted)
    assert abs(result - 0.85) < 0.001


def test_compute_overall_confidence_nested():
    """Test compute_overall_confidence with nested source evidence."""
    extracted = {
        "program_name": {"value": "Test", "source_text": "Test", "confidence": 1.0},
        "dates": {
            "application_deadline": {"value": "2025-01-15", "source_text": "Jan 15", "confidence": 0.8},
            "decision_date": {"value": None, "source_text": None, "confidence": 0.0},
        },
        "requirements": {
            "ielts_score": {"value": 6.5, "source_text": "IELTS 6.5", "confidence": 0.9},
        },
    }
    # Scores: 1.0, 0.8, 0.0, 0.9 → mean = 2.7/4 = 0.675
    result = compute_overall_confidence(extracted)
    assert abs(result - 0.675) < 0.001


def test_compute_overall_confidence_empty():
    """Test compute_overall_confidence with no confidence scores."""
    extracted = {"some_field": "plain_value"}
    result = compute_overall_confidence(extracted)
    assert result == 0.0


def test_compute_overall_confidence_all_zero():
    """Test compute_overall_confidence when all scores are zero."""
    extracted = {
        "field_a": {"value": None, "source_text": None, "confidence": 0.0},
        "field_b": {"value": None, "source_text": None, "confidence": 0.0},
    }
    result = compute_overall_confidence(extracted)
    assert result == 0.0
