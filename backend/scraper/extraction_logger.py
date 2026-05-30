"""Extraction logger for recording LLM extraction attempts.

Logs every LLM extraction request (success or failure) to the
extraction_logs collection in MongoDB for debugging, prompt improvement
analysis, and accuracy comparison across versions.
"""

from datetime import datetime, timezone
from typing import Optional


async def log_extraction(
    url: str,
    prompt: str,
    response: Optional[str],
    error: Optional[str],
    error_type: Optional[str],
    execution_time_ms: float,
    extraction_version: str,
    db,
) -> str:
    """Log an LLM extraction attempt.

    Always called after an LLM request, whether successful or failed.

    Args:
        url: The source page URL.
        prompt: The full prompt sent to the LLM.
        response: The raw LLM response JSON string (None if failed before response).
        error: Error message if extraction failed, None otherwise.
        error_type: Error classification (e.g., "timeout", "parse_error", "api_error").
        execution_time_ms: Time taken for the LLM call in milliseconds.
        extraction_version: Version identifier (e.g., "v1.0").
        db: Motor database instance.

    Returns:
        The inserted extraction_log _id as string.
    """
    extraction_logs = db["extraction_logs"]

    document = {
        "url": url,
        "prompt": prompt,
        "response": response,
        "error": error,
        "error_type": error_type,
        "execution_time_ms": execution_time_ms,
        "extraction_version": extraction_version,
        "timestamp": datetime.now(timezone.utc),
    }

    result = await extraction_logs.insert_one(document)
    return str(result.inserted_id)
