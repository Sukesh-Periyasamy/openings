"""Full scraping pipeline orchestrator.

Loads the seed file, iterates over each university and its admission URLs,
and orchestrates the full pipeline:
fetch → snapshot storage → markdown conversion → LLM extraction → field validation → MongoDB storage.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from backend.api.db.connection import get_database
from backend.scraper.extractor_llm import ExtractionError, extract_with_llm
from backend.scraper.fetcher import FetchError, fetch_page
from backend.scraper.markdown_converter import convert_to_markdown
from backend.scraper.snapshot_storage import store_snapshot
from backend.scraper.validator import validate_program_record

logger = logging.getLogger(__name__)

DEFAULT_EXTRACTION_VERSION = "v1.0"


@dataclass
class PipelineResult:
    """Result summary from a full pipeline run."""

    success_count: int = 0
    failure_count: int = 0
    errors: list[dict] = field(default_factory=list)


def compute_overall_confidence(extracted: dict) -> float:
    """Compute overall confidence as the mean of per-field confidence scores.

    Traverses the extracted data looking for source_evidence-style entries
    (dicts with a "confidence" key) and computes the arithmetic mean.

    Args:
        extracted: The LLM extraction result dict with source_evidence structure.

    Returns:
        The mean confidence score (float in [0, 1]), or 0.0 if no scores found.
    """
    scores = []
    _collect_confidence_scores(extracted, scores)
    if not scores:
        return 0.0
    return sum(scores) / len(scores)


def _collect_confidence_scores(obj: object, scores: list[float]) -> None:
    """Recursively collect confidence scores from nested dicts."""
    if not isinstance(obj, dict):
        return
    # If this dict has a "confidence" key and a "value" key, it's a source_evidence entry
    if "confidence" in obj and "value" in obj:
        try:
            score = float(obj["confidence"])
            scores.append(score)
        except (TypeError, ValueError):
            pass
        return
    # Otherwise recurse into values
    for value in obj.values():
        if isinstance(value, dict):
            _collect_confidence_scores(value, scores)


async def run_pipeline(
    seed_file: str,
    extraction_version: str = DEFAULT_EXTRACTION_VERSION,
) -> PipelineResult:
    """Run the full scraping pipeline for all universities in the seed file.

    Pipeline stages per URL:
    1. Playwright fetch (rendered HTML)
    2. Snapshot storage (deduplication by content hash)
    3. Markdown conversion
    4. LLM extraction (with source evidence)
    5. Field validation
    6. MongoDB storage

    On stage failure: logs error with stage name, URL, and details;
    skips subsequent stages for that URL; continues with remaining URLs.

    Args:
        seed_file: Path to the universities.json seed file.
        extraction_version: Version identifier for extraction (default "v1.0").

    Returns:
        A PipelineResult with counts of successes, failures, and error details.
    """
    result = PipelineResult()
    db = get_database()

    # Load seed file
    try:
        with open(seed_file, "r", encoding="utf-8") as f:
            universities = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        logger.error("Failed to load seed file '%s': %s", seed_file, e)
        result.errors.append({
            "stage": "seed_file_load",
            "university": None,
            "url": None,
            "error": f"Failed to load seed file: {e}",
        })
        result.failure_count += 1
        return result

    logger.info("Loaded %d universities from seed file", len(universities))

    for university in universities:
        university_name = university.get("name", "Unknown")
        admission_urls = university.get("admission_urls", [])

        for url in admission_urls:
            try:
                await _process_url(url, university, db, result, extraction_version)
            except Exception as e:
                error_detail = {
                    "stage": "unexpected",
                    "university": university_name,
                    "url": url,
                    "error": str(e),
                }
                result.errors.append(error_detail)
                result.failure_count += 1
                logger.error(
                    "Unexpected error processing %s (%s): %s",
                    university_name,
                    url,
                    e,
                )

    logger.info(
        "Pipeline complete: %d successes, %d failures",
        result.success_count,
        result.failure_count,
    )

    return result


async def _process_url(
    url: str,
    university_config: dict,
    db,
    result: PipelineResult,
    extraction_version: str,
) -> None:
    """Process a single admission URL through the full pipeline.

    Stages executed in order:
    1. Playwright fetch
    2. Snapshot storage
    3. Markdown conversion
    4. LLM extraction (with source evidence)
    5. Field validation
    6. MongoDB storage

    On any stage failure, logs the error and returns (skipping subsequent stages).

    Args:
        url: The admission page URL to process.
        university_config: University metadata dict from the seed file.
        db: The Motor async database instance.
        result: The PipelineResult to update with success/failure counts.
        extraction_version: Version identifier for extraction.
    """
    university_name = university_config.get("name", "Unknown")

    # Stage 1: Playwright fetch
    try:
        logger.info("Stage [fetch]: Fetching %s (%s)", university_name, url)
        html = await fetch_page(url)
    except (FetchError, Exception) as e:
        _record_stage_failure(result, "fetch", university_name, url, e)
        return

    # Stage 2: Snapshot storage
    try:
        logger.info("Stage [snapshot]: Storing snapshot for %s", url)
        await store_snapshot(url, html, convert_to_markdown(html), db)
    except Exception as e:
        _record_stage_failure(result, "snapshot_storage", university_name, url, e)
        return

    # Stage 3: Markdown conversion
    try:
        logger.info("Stage [markdown]: Converting HTML to markdown for %s", url)
        markdown_text = convert_to_markdown(html)
        if not markdown_text.strip():
            raise ValueError("Empty markdown content after conversion")
    except Exception as e:
        _record_stage_failure(result, "markdown_conversion", university_name, url, e)
        return

    # Stage 4: LLM extraction (with source evidence)
    try:
        logger.info("Stage [extraction]: Extracting data via LLM for %s", url)
        extracted = await extract_with_llm(
            markdown_text,
            university_config,
            extraction_version=extraction_version,
            url=url,
            db=db,
        )
    except (ExtractionError, Exception) as e:
        _record_stage_failure(result, "llm_extraction", university_name, url, e)
        return

    # Stage 5: Field validation
    try:
        logger.info("Stage [validation]: Validating extracted fields for %s", url)
        validation_result = validate_program_record(extracted)
        validated = validation_result.record
        if validation_result.errors:
            logger.warning(
                "Validation warnings for %s: %d field(s) corrected",
                url,
                len(validation_result.errors),
            )
    except Exception as e:
        _record_stage_failure(result, "validation", university_name, url, e)
        return

    # Stage 6: MongoDB storage
    try:
        logger.info("Stage [storage]: Storing program record for %s", url)
        overall_confidence = compute_overall_confidence(extracted)

        now = datetime.now(timezone.utc)
        programs_collection = db["programs"]

        # Get existing record for change tracking
        old_record = await programs_collection.find_one({"source_url": url})

        # Prepare document for upsert
        document = {
            **validated,
            "extraction_version": extraction_version,
            "overall_confidence": overall_confidence,
            "source_url": url,
            "last_checked_at": now,
            "last_updated_at": now,
        }

        # Add university_id reference if we can find it
        universities_collection = db["universities"]
        uni_doc = await universities_collection.find_one(
            {"name": university_name}
        )
        if uni_doc:
            document["university_id"] = str(uni_doc["_id"])

        if old_record:
            await programs_collection.update_one(
                {"source_url": url},
                {"$set": document},
            )
        else:
            document["created_at"] = now
            await programs_collection.insert_one(document)

    except Exception as e:
        _record_stage_failure(result, "mongodb_storage", university_name, url, e)
        return

    result.success_count += 1
    logger.info("Successfully processed %s (%s)", university_name, url)


def _record_stage_failure(
    result: PipelineResult,
    stage: str,
    university_name: str,
    url: str,
    error: Exception,
) -> None:
    """Record a stage failure in the pipeline result and log it.

    Args:
        result: The PipelineResult to update.
        stage: The name of the failed stage.
        university_name: The university being processed.
        url: The URL being processed.
        error: The exception that occurred.
    """
    error_detail = {
        "stage": stage,
        "university": university_name,
        "url": url,
        "error": str(error),
    }
    result.errors.append(error_detail)
    result.failure_count += 1
    logger.error(
        "Stage [%s] failed for %s (%s): %s",
        stage,
        university_name,
        url,
        error,
    )


if __name__ == "__main__":
    import asyncio
    import os
    import sys

    from backend.api.db.connection import close_mongodb_connection, connect_to_mongodb

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    async def _main():
        seed_file = os.environ.get(
            "SEED_FILE",
            os.path.join(os.path.dirname(__file__), "..", "data", "universities.json"),
        )
        seed_file = os.path.abspath(seed_file)

        logger.info("Starting scraping pipeline with seed file: %s", seed_file)
        await connect_to_mongodb()

        try:
            result = await run_pipeline(seed_file)
            logger.info(
                "Pipeline finished — %d successes, %d failures",
                result.success_count,
                result.failure_count,
            )
            if result.errors:
                logger.warning("Errors encountered:")
                for error in result.errors:
                    logger.warning(
                        "  [%s] %s (%s): %s",
                        error.get("stage"),
                        error.get("university"),
                        error.get("url"),
                        error.get("error"),
                    )
        finally:
            await close_mongodb_connection()

        if result.success_count == 0 and result.failure_count > 0:
            sys.exit(1)

    asyncio.run(_main())
