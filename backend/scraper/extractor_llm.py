"""LLM-based extractor for structured admission data with source evidence.

Uses the OpenAI API (or compatible) to extract ProgramRecord fields from
markdown-converted page content, returning source_evidence (value, source_text,
confidence) for each extracted field.
"""

import json
import os
import time
from typing import Optional

import httpx

from backend.scraper.extraction_logger import log_extraction


class ExtractionError(Exception):
    """Raised when LLM extraction fails to produce valid structured data."""


EXTRACTION_PROMPT_V1 = """\
You are a data extraction assistant. Extract structured admission information \
from the following university page content (in markdown format).

University context:
- Name: {university_name}
- Short name: {short_name}
- Country: {country}
- City: {city}
- Website: {website}

For EACH field you extract, provide:
- "value": the extracted value
- "source_text": the EXACT text from the markdown that supports this value
- "confidence": a score from 0 to 1 indicating your certainty

If you cannot find a field, set value to null, source_text to null, and confidence to 0.

Return a JSON object with this structure:
{{
  "program_name": {{"value": "<string>", "source_text": "<exact quote>", "confidence": <float>}},
  "degree_type": {{"value": "<string or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
  "department": {{"value": "<string or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
  "admission_status": {{"value": "<OPEN|CLOSED|UPCOMING|EXTENDED or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
  "intake": {{"value": "<string or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
  "dates": {{
    "application_open_date": {{"value": "<YYYY-MM-DD or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "application_deadline": {{"value": "<YYYY-MM-DD or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "decision_date": {{"value": "<YYYY-MM-DD or null>", "source_text": "<exact quote or null>", "confidence": <float>}}
  }},
  "requirements": {{
    "ielts_score": {{"value": "<float or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "toefl_score": {{"value": "<int or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "gre_required": {{"value": "<bool or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "minimum_gpa": {{"value": "<float or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "lor_count": {{"value": "<int or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "sop_required": {{"value": "<bool or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "work_experience_required": {{"value": "<bool or null>", "source_text": "<exact quote or null>", "confidence": <float>}}
  }},
  "finance": {{
    "application_fee": {{"value": {{"amount": <float>, "currency": "<str>"}}, "source_text": "<exact quote or null>", "confidence": <float>}},
    "tuition_fee": {{"value": {{"amount": <float>, "currency": "<str>"}}, "source_text": "<exact quote or null>", "confidence": <float>}}
  }},
  "links": {{
    "program_page": {{"value": "<URL or null>", "source_text": null, "confidence": <float>}},
    "admission_page": {{"value": "<URL or null>", "source_text": null, "confidence": <float>}},
    "apply_link": {{"value": "<URL or null>", "source_text": null, "confidence": <float>}}
  }}
}}

Respond with ONLY the JSON object, no additional text or markdown formatting.

Page content (markdown):
{markdown_text}
"""

_OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"
_DEFAULT_MODEL = "gpt-3.5-turbo"
_REQUEST_TIMEOUT = 30.0


async def extract_with_llm(
    markdown_text: str,
    university_config: dict,
    *,
    extraction_version: str = "v1.0",
    url: Optional[str] = None,
    db=None,
) -> dict:
    """Extract structured program data from markdown text using an LLM.

    Args:
        markdown_text: The page content in markdown format to extract data from.
        university_config: Dictionary with university metadata (name, short_name,
            country, city, website).
        extraction_version: Version identifier for the extraction prompt (default "v1.0").
        url: The source page URL (used for logging).
        db: Motor database instance (used for logging). If None, logging is skipped.

    Returns:
        A dictionary of extracted fields with source_evidence structure.

    Raises:
        ExtractionError: If the API call fails or the response cannot be parsed
            as valid JSON.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ExtractionError("OPENAI_API_KEY environment variable is not set")

    model = os.environ.get("OPENAI_MODEL", _DEFAULT_MODEL)
    api_url = os.environ.get("OPENAI_API_URL", _OPENAI_API_URL)

    prompt = EXTRACTION_PROMPT_V1.format(
        university_name=university_config.get("name", ""),
        short_name=university_config.get("short_name", ""),
        country=university_config.get("country", ""),
        city=university_config.get("city", ""),
        website=university_config.get("website", ""),
        markdown_text=markdown_text[:8000],  # Truncate to avoid token limits
    )

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You are a precise data extraction assistant. Always respond with valid JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.0,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    start_time = time.time()
    raw_response: Optional[str] = None
    error_msg: Optional[str] = None
    error_type: Optional[str] = None

    try:
        async with httpx.AsyncClient(timeout=_REQUEST_TIMEOUT) as client:
            response = await client.post(api_url, json=payload, headers=headers)
            response.raise_for_status()
    except httpx.TimeoutException as e:
        error_msg = f"LLM API request timed out: {e}"
        error_type = "timeout"
        execution_time_ms = (time.time() - start_time) * 1000
        await _log_if_possible(
            url, prompt, raw_response, error_msg, error_type,
            execution_time_ms, extraction_version, db,
        )
        raise ExtractionError(error_msg) from e
    except httpx.HTTPStatusError as e:
        error_msg = f"LLM API returned status {e.response.status_code}: {e.response.text}"
        error_type = "api_error"
        execution_time_ms = (time.time() - start_time) * 1000
        await _log_if_possible(
            url, prompt, raw_response, error_msg, error_type,
            execution_time_ms, extraction_version, db,
        )
        raise ExtractionError(error_msg) from e
    except httpx.RequestError as e:
        error_msg = f"LLM API request failed: {e}"
        error_type = "api_error"
        execution_time_ms = (time.time() - start_time) * 1000
        await _log_if_possible(
            url, prompt, raw_response, error_msg, error_type,
            execution_time_ms, extraction_version, db,
        )
        raise ExtractionError(error_msg) from e

    # Parse the API response envelope
    try:
        response_data = response.json()
    except (json.JSONDecodeError, ValueError) as e:
        error_msg = f"Failed to decode API response as JSON: {e}"
        error_type = "parse_error"
        execution_time_ms = (time.time() - start_time) * 1000
        await _log_if_possible(
            url, prompt, raw_response, error_msg, error_type,
            execution_time_ms, extraction_version, db,
        )
        raise ExtractionError(error_msg) from e

    try:
        content = response_data["choices"][0]["message"]["content"]
        raw_response = content
    except (KeyError, IndexError) as e:
        error_msg = f"Unexpected API response structure: {response_data}"
        error_type = "parse_error"
        execution_time_ms = (time.time() - start_time) * 1000
        await _log_if_possible(
            url, prompt, raw_response, error_msg, error_type,
            execution_time_ms, extraction_version, db,
        )
        raise ExtractionError(error_msg) from e

    # Strip markdown code fences if present
    content = content.strip()
    if content.startswith("```"):
        lines = content.split("\n")
        # Remove first line (```json or ```) and last line (```)
        lines = [line for line in lines[1:] if not line.strip() == "```"]
        content = "\n".join(lines)

    try:
        extracted = json.loads(content)
    except json.JSONDecodeError as e:
        error_msg = f"LLM response is not valid JSON: {e}. Response content: {content[:500]}"
        error_type = "parse_error"
        execution_time_ms = (time.time() - start_time) * 1000
        await _log_if_possible(
            url, prompt, raw_response, error_msg, error_type,
            execution_time_ms, extraction_version, db,
        )
        raise ExtractionError(error_msg) from e

    if not isinstance(extracted, dict):
        error_msg = f"LLM response is not a JSON object, got {type(extracted).__name__}"
        error_type = "parse_error"
        execution_time_ms = (time.time() - start_time) * 1000
        await _log_if_possible(
            url, prompt, raw_response, error_msg, error_type,
            execution_time_ms, extraction_version, db,
        )
        raise ExtractionError(error_msg)

    # Check for empty results (all top-level values are None/null or empty)
    if _is_empty_result(extracted):
        error_msg = "LLM returned empty extraction result (all fields null)"
        error_type = "empty_result"
        execution_time_ms = (time.time() - start_time) * 1000
        await _log_if_possible(
            url, prompt, raw_response, error_msg, error_type,
            execution_time_ms, extraction_version, db,
        )
        raise ExtractionError(error_msg)

    # Log successful extraction
    execution_time_ms = (time.time() - start_time) * 1000
    await _log_if_possible(
        url, prompt, raw_response, None, None,
        execution_time_ms, extraction_version, db,
    )

    return extracted


def _is_empty_result(extracted: dict) -> bool:
    """Check if the extraction result is effectively empty.

    Returns True if all extracted field values are None. Checks both
    source_evidence style ({"value": ..., "confidence": ...}) and nested
    dicts (dates, requirements, finance, links).
    """
    for key, value in extracted.items():
        if value is None:
            continue
        if isinstance(value, dict):
            # Check source_evidence style: {"value": ..., "confidence": ...}
            if "value" in value:
                if value.get("value") is not None:
                    return False
            else:
                # Nested dict (dates, requirements, finance, links)
                for sub_key, sub_value in value.items():
                    if isinstance(sub_value, dict) and "value" in sub_value:
                        if sub_value.get("value") is not None:
                            return False
                    elif sub_value is not None and sub_key != "confidence" and sub_key != "source_text":
                        return False
        elif value is not None:
            return False
    return True


async def _log_if_possible(
    url: Optional[str],
    prompt: str,
    response: Optional[str],
    error: Optional[str],
    error_type: Optional[str],
    execution_time_ms: float,
    extraction_version: str,
    db,
) -> None:
    """Log extraction attempt if db is available."""
    if db is None or url is None:
        return
    try:
        await log_extraction(
            url=url,
            prompt=prompt,
            response=response,
            error=error,
            error_type=error_type,
            execution_time_ms=execution_time_ms,
            extraction_version=extraction_version,
            db=db,
        )
    except Exception:
        # Don't let logging failures break extraction
        pass
