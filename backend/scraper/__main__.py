"""CLI entry point for the scraping pipeline.

Usage:
    python -m backend.scraper.pipeline

Triggers the full scraping pipeline using the default seed file
(backend/data/universities.json).
"""

import asyncio
import logging
import os
import sys

from backend.api.db.connection import close_mongodb_connection, connect_to_mongodb
from backend.scraper.pipeline import run_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


async def main():
    """Run the scraping pipeline end-to-end."""
    # Determine seed file path
    seed_file = os.environ.get(
        "SEED_FILE",
        os.path.join(os.path.dirname(__file__), "..", "data", "universities.json"),
    )
    seed_file = os.path.abspath(seed_file)

    logger.info("Starting scraping pipeline with seed file: %s", seed_file)

    # Connect to MongoDB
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
                logger.warning("  %s (%s): %s", error.get("university"), error.get("url"), error.get("error"))
    finally:
        await close_mongodb_connection()

    # Exit with non-zero code if there were failures and no successes
    if result.success_count == 0 and result.failure_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
