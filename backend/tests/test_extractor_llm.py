"""Tests for the LLM extractor with source evidence and extraction logging."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from backend.scraper.extractor_llm import (
    ExtractionError,
    EXTRACTION_PROMPT_V1,
    extract_with_llm,
    _is_empty_result,
)


@pytest.fixture
def university_config():
    """Sample university configuration."""
    return {
        "name": "Technical University of Munich",
        "short_name": "TUM",
        "country": "Germany",
        "city": "Munich",
        "website": "https://www.tum.de",
    }


@pytest.fixture
def valid_llm_response():
    """A valid JSON response with source_evidence structure."""
    return {
        "program_name": {"value": "M.Sc. Computer Science", "source_text": "# M.Sc. Computer Science", "confidence": 0.95},
        "degree_type": {"value": "Masters", "source_text": "Master of Science", "confidence": 0.9},
        "department": {"value": "Informatics", "source_text": "Department of Informatics", "confidence": 0.85},
        "admission_status": {"value": "OPEN", "source_text": "Applications are now open", "confidence": 0.9},
        "intake": {"value": "Winter 2025", "source_text": "Winter Semester 2025", "confidence": 0.88},
        "dates": {
            "application_open_date": {"value": "2024-11-01", "source_text": "Opens November 1, 2024", "confidence": 0.85},
            "application_deadline": {"value": "2025-01-15", "source_text": "Deadline: January 15, 2025", "confidence": 0.92},
            "decision_date": {"value": "2025-03-01", "source_text": "Decisions by March 1", "confidence": 0.8},
        },
        "requirements": {
            "ielts_score": {"value": 6.5, "source_text": "IELTS: minimum 6.5", "confidence": 0.95},
            "toefl_score": {"value": 88, "source_text": "TOEFL iBT: 88", "confidence": 0.93},
            "gre_required": {"value": False, "source_text": "GRE is not required", "confidence": 0.9},
            "minimum_gpa": {"value": 3.0, "source_text": "Minimum GPA of 3.0", "confidence": 0.88},
            "lor_count": {"value": 2, "source_text": "Two letters of recommendation", "confidence": 0.85},
            "sop_required": {"value": True, "source_text": "Statement of purpose required", "confidence": 0.9},
            "work_experience_required": {"value": False, "source_text": None, "confidence": 0.6},
        },
        "finance": {
            "application_fee": {"value": {"amount": 0, "currency": "EUR"}, "source_text": "No application fee", "confidence": 0.9},
            "tuition_fee": {"value": {"amount": 300, "currency": "EUR"}, "source_text": "Semester fee: 300 EUR", "confidence": 0.85},
        },
        "links": {
            "program_page": {"value": "https://www.tum.de/cs", "source_text": None, "confidence": 0.7},
            "admission_page": {"value": "https://www.tum.de/apply", "source_text": None, "confidence": 0.7},
            "apply_link": {"value": "https://campus.tum.de/apply", "source_text": None, "confidence": 0.7},
        },
    }


@pytest.fixture
def mock_db():
    """Mock database for extraction logging."""
    db = MagicMock()
    collection = MagicMock()
    collection.insert_one = AsyncMock(return_value=MagicMock(inserted_id="log123"))
    db.__getitem__ = MagicMock(return_value=collection)
    return db


def _make_openai_response(content: str) -> httpx.Response:
    """Create a mock httpx.Response mimicking OpenAI API response."""
    body = {
        "choices": [
            {
                "message": {
                    "content": content,
                }
            }
        ]
    }
    return httpx.Response(
        status_code=200,
        json=body,
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )


@pytest.mark.asyncio
async def test_extract_with_llm_success(university_config, valid_llm_response):
    """Test successful extraction with valid LLM response."""
    mock_response = _make_openai_response(json.dumps(valid_llm_response))

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await extract_with_llm("# Some markdown content", university_config)

    assert result == valid_llm_response
    assert result["program_name"]["value"] == "M.Sc. Computer Science"
    assert result["program_name"]["source_text"] == "# M.Sc. Computer Science"
    assert result["program_name"]["confidence"] == 0.95
    assert result["admission_status"]["value"] == "OPEN"


@pytest.mark.asyncio
async def test_extract_with_llm_strips_markdown_fences(
    university_config, valid_llm_response
):
    """Test that markdown code fences are stripped from LLM response."""
    content_with_fences = f"```json\n{json.dumps(valid_llm_response)}\n```"
    mock_response = _make_openai_response(content_with_fences)

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await extract_with_llm("# Some markdown content", university_config)

    assert result == valid_llm_response


@pytest.mark.asyncio
async def test_extract_with_llm_missing_api_key(university_config):
    """Test that missing API key raises ExtractionError."""
    with patch.dict("os.environ", {}, clear=True):
        import os
        os.environ.pop("OPENAI_API_KEY", None)
        with pytest.raises(ExtractionError, match="OPENAI_API_KEY"):
            await extract_with_llm("# Some markdown", university_config)


@pytest.mark.asyncio
async def test_extract_with_llm_api_error(university_config):
    """Test that HTTP errors from the API raise ExtractionError."""
    error_response = httpx.Response(
        status_code=429,
        text="Rate limit exceeded",
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = error_response
            with pytest.raises(ExtractionError, match="status 429"):
                await extract_with_llm("# Some markdown", university_config)


@pytest.mark.asyncio
async def test_extract_with_llm_invalid_json_response(university_config):
    """Test that non-JSON LLM content raises ExtractionError."""
    mock_response = _make_openai_response("This is not JSON at all")

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            with pytest.raises(ExtractionError, match="not valid JSON"):
                await extract_with_llm("# Some markdown", university_config)


@pytest.mark.asyncio
async def test_extract_with_llm_non_dict_response(university_config):
    """Test that a JSON array response raises ExtractionError."""
    mock_response = _make_openai_response(json.dumps(["not", "a", "dict"]))

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            with pytest.raises(ExtractionError, match="not a JSON object"):
                await extract_with_llm("# Some markdown", university_config)


@pytest.mark.asyncio
async def test_extract_with_llm_network_error(university_config):
    """Test that network errors raise ExtractionError."""
    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.side_effect = httpx.ConnectError("Connection refused")
            with pytest.raises(ExtractionError, match="request failed"):
                await extract_with_llm("# Some markdown", university_config)


@pytest.mark.asyncio
async def test_extract_with_llm_unexpected_response_structure(university_config):
    """Test that unexpected API response structure raises ExtractionError."""
    bad_response = httpx.Response(
        status_code=200,
        json={"unexpected": "structure"},
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = bad_response
            with pytest.raises(ExtractionError, match="Unexpected API response"):
                await extract_with_llm("# Some markdown", university_config)


@pytest.mark.asyncio
async def test_extract_with_llm_partial_fields(university_config):
    """Test that partial extraction with null fields is accepted."""
    partial_response = {
        "program_name": {"value": "M.Sc. Computer Science", "source_text": "# M.Sc. Computer Science", "confidence": 0.9},
        "degree_type": {"value": None, "source_text": None, "confidence": 0},
        "department": {"value": None, "source_text": None, "confidence": 0},
        "admission_status": {"value": None, "source_text": None, "confidence": 0},
        "intake": {"value": None, "source_text": None, "confidence": 0},
        "dates": {
            "application_open_date": {"value": None, "source_text": None, "confidence": 0},
            "application_deadline": {"value": "2025-01-15", "source_text": "Deadline: Jan 15", "confidence": 0.85},
            "decision_date": {"value": None, "source_text": None, "confidence": 0},
        },
        "requirements": {
            "ielts_score": {"value": None, "source_text": None, "confidence": 0},
            "toefl_score": {"value": None, "source_text": None, "confidence": 0},
            "gre_required": {"value": None, "source_text": None, "confidence": 0},
            "minimum_gpa": {"value": None, "source_text": None, "confidence": 0},
            "lor_count": {"value": None, "source_text": None, "confidence": 0},
            "sop_required": {"value": None, "source_text": None, "confidence": 0},
            "work_experience_required": {"value": None, "source_text": None, "confidence": 0},
        },
        "finance": {
            "application_fee": {"value": None, "source_text": None, "confidence": 0},
            "tuition_fee": {"value": None, "source_text": None, "confidence": 0},
        },
        "links": {
            "program_page": {"value": None, "source_text": None, "confidence": 0},
            "admission_page": {"value": None, "source_text": None, "confidence": 0},
            "apply_link": {"value": None, "source_text": None, "confidence": 0},
        },
    }
    mock_response = _make_openai_response(json.dumps(partial_response))

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await extract_with_llm("# Some markdown content", university_config)

    assert result["program_name"]["value"] == "M.Sc. Computer Science"
    assert result["degree_type"]["value"] is None
    assert result["degree_type"]["confidence"] == 0
    assert result["dates"]["application_deadline"]["value"] == "2025-01-15"


@pytest.mark.asyncio
async def test_extract_with_llm_timeout(university_config):
    """Test that timeout errors are handled with correct error_type."""
    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.side_effect = httpx.ReadTimeout("Read timed out")
            with pytest.raises(ExtractionError, match="timed out"):
                await extract_with_llm("# Some markdown", university_config)


@pytest.mark.asyncio
async def test_extract_with_llm_logs_success(university_config, valid_llm_response, mock_db):
    """Test that successful extraction is logged via extraction_logger."""
    mock_response = _make_openai_response(json.dumps(valid_llm_response))

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await extract_with_llm(
                "# Some markdown content",
                university_config,
                url="https://www.tum.de/cs",
                db=mock_db,
            )

    assert result == valid_llm_response
    # Verify log was written
    mock_db["extraction_logs"].insert_one.assert_called_once()
    log_doc = mock_db["extraction_logs"].insert_one.call_args[0][0]
    assert log_doc["url"] == "https://www.tum.de/cs"
    assert log_doc["error"] is None
    assert log_doc["error_type"] is None
    assert log_doc["extraction_version"] == "v1.0"
    assert log_doc["execution_time_ms"] > 0


@pytest.mark.asyncio
async def test_extract_with_llm_logs_failure(university_config, mock_db):
    """Test that failed extraction is logged with error details."""
    error_response = httpx.Response(
        status_code=500,
        text="Internal Server Error",
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = error_response
            with pytest.raises(ExtractionError):
                await extract_with_llm(
                    "# Some markdown",
                    university_config,
                    url="https://www.tum.de/cs",
                    db=mock_db,
                )

    # Verify error log was written
    mock_db["extraction_logs"].insert_one.assert_called_once()
    log_doc = mock_db["extraction_logs"].insert_one.call_args[0][0]
    assert log_doc["url"] == "https://www.tum.de/cs"
    assert log_doc["error"] is not None
    assert log_doc["error_type"] == "api_error"


@pytest.mark.asyncio
async def test_extract_with_llm_logs_timeout(university_config, mock_db):
    """Test that timeout errors are logged with error_type 'timeout'."""
    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.side_effect = httpx.ReadTimeout("Read timed out")
            with pytest.raises(ExtractionError):
                await extract_with_llm(
                    "# Some markdown",
                    university_config,
                    url="https://www.tum.de/cs",
                    db=mock_db,
                )

    mock_db["extraction_logs"].insert_one.assert_called_once()
    log_doc = mock_db["extraction_logs"].insert_one.call_args[0][0]
    assert log_doc["error_type"] == "timeout"


@pytest.mark.asyncio
async def test_extract_with_llm_logs_parse_error(university_config, mock_db):
    """Test that parse errors are logged with error_type 'parse_error'."""
    mock_response = _make_openai_response("This is not JSON")

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            with pytest.raises(ExtractionError):
                await extract_with_llm(
                    "# Some markdown",
                    university_config,
                    url="https://www.tum.de/cs",
                    db=mock_db,
                )

    mock_db["extraction_logs"].insert_one.assert_called_once()
    log_doc = mock_db["extraction_logs"].insert_one.call_args[0][0]
    assert log_doc["error_type"] == "parse_error"


@pytest.mark.asyncio
async def test_extract_with_llm_empty_result(university_config):
    """Test that empty extraction results raise ExtractionError."""
    empty_response = {
        "program_name": {"value": None, "source_text": None, "confidence": 0},
        "degree_type": {"value": None, "source_text": None, "confidence": 0},
        "department": {"value": None, "source_text": None, "confidence": 0},
        "admission_status": {"value": None, "source_text": None, "confidence": 0},
        "intake": {"value": None, "source_text": None, "confidence": 0},
        "dates": {
            "application_open_date": {"value": None, "source_text": None, "confidence": 0},
            "application_deadline": {"value": None, "source_text": None, "confidence": 0},
            "decision_date": {"value": None, "source_text": None, "confidence": 0},
        },
        "requirements": {
            "ielts_score": {"value": None, "source_text": None, "confidence": 0},
            "toefl_score": {"value": None, "source_text": None, "confidence": 0},
            "gre_required": {"value": None, "source_text": None, "confidence": 0},
            "minimum_gpa": {"value": None, "source_text": None, "confidence": 0},
            "lor_count": {"value": None, "source_text": None, "confidence": 0},
            "sop_required": {"value": None, "source_text": None, "confidence": 0},
            "work_experience_required": {"value": None, "source_text": None, "confidence": 0},
        },
        "finance": {
            "application_fee": {"value": None, "source_text": None, "confidence": 0},
            "tuition_fee": {"value": None, "source_text": None, "confidence": 0},
        },
        "links": {
            "program_page": {"value": None, "source_text": None, "confidence": 0},
            "admission_page": {"value": None, "source_text": None, "confidence": 0},
            "apply_link": {"value": None, "source_text": None, "confidence": 0},
        },
    }
    mock_response = _make_openai_response(json.dumps(empty_response))

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            with pytest.raises(ExtractionError, match="empty extraction result"):
                await extract_with_llm("# Some markdown", university_config)


@pytest.mark.asyncio
async def test_extract_with_llm_extraction_version(university_config, valid_llm_response, mock_db):
    """Test that extraction_version parameter is passed to the logger."""
    mock_response = _make_openai_response(json.dumps(valid_llm_response))

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            await extract_with_llm(
                "# Some markdown",
                university_config,
                extraction_version="v2.0",
                url="https://www.tum.de/cs",
                db=mock_db,
            )

    log_doc = mock_db["extraction_logs"].insert_one.call_args[0][0]
    assert log_doc["extraction_version"] == "v2.0"


@pytest.mark.asyncio
async def test_extract_with_llm_no_logging_without_db(university_config, valid_llm_response):
    """Test that extraction works without db (logging is skipped)."""
    mock_response = _make_openai_response(json.dumps(valid_llm_response))

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            # No db or url passed — should not raise
            result = await extract_with_llm("# Some markdown", university_config)

    assert result == valid_llm_response


@pytest.mark.asyncio
async def test_extract_with_llm_uses_markdown_prompt(university_config, valid_llm_response):
    """Test that the prompt uses EXTRACTION_PROMPT_V1 with markdown_text placeholder."""
    mock_response = _make_openai_response(json.dumps(valid_llm_response))

    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            await extract_with_llm("# Test Markdown Content", university_config)

    # Verify the prompt sent contains the markdown content
    call_args = mock_post.call_args
    payload = call_args[1]["json"] if "json" in call_args[1] else call_args[0][1]
    user_message = payload["messages"][1]["content"]
    assert "# Test Markdown Content" in user_message
    assert "Page content (markdown):" in user_message


def test_is_empty_result_all_null():
    """Test _is_empty_result returns True when all values are null."""
    data = {
        "program_name": {"value": None, "source_text": None, "confidence": 0},
        "dates": {
            "application_deadline": {"value": None, "source_text": None, "confidence": 0},
        },
    }
    assert _is_empty_result(data) is True


def test_is_empty_result_has_value():
    """Test _is_empty_result returns False when at least one value exists."""
    data = {
        "program_name": {"value": "M.Sc. CS", "source_text": "M.Sc. CS", "confidence": 0.9},
        "dates": {
            "application_deadline": {"value": None, "source_text": None, "confidence": 0},
        },
    }
    assert _is_empty_result(data) is False


def test_extraction_prompt_v1_contains_source_evidence():
    """Test that EXTRACTION_PROMPT_V1 requests source_evidence fields."""
    assert "source_text" in EXTRACTION_PROMPT_V1
    assert "confidence" in EXTRACTION_PROMPT_V1
    assert "markdown format" in EXTRACTION_PROMPT_V1
    assert "markdown_text" in EXTRACTION_PROMPT_V1
