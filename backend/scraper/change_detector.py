"""Change detection for scraped page content.

Compares a newly computed content hash against the stored hash in MongoDB
to determine whether a page has changed and re-extraction is needed.
"""

from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorDatabase


async def has_content_changed(url: str, new_hash: str, db: AsyncIOMotorDatabase) -> bool:
    """Check whether page content has changed by comparing hashes.

    Queries the programs collection for a document matching the given
    source_url and compares its stored content_hash with the new hash.

    If no document exists for the URL (first scrape), returns True to
    trigger extraction.

    When the hash matches (content unchanged), updates only the
    last_checked_at timestamp and returns False.

    Args:
        url: The source URL of the scraped page.
        new_hash: The SHA-256 hex digest of the newly fetched content.
        db: The Motor async database instance.

    Returns:
        True if content has changed (or is new), False if unchanged.
    """
    programs = db["programs"]

    existing = await programs.find_one(
        {"source_url": url},
        {"content_hash": 1}
    )

    if existing is None:
        # First time seeing this URL — treat as changed to trigger extraction
        return True

    stored_hash = existing.get("content_hash")

    if stored_hash == new_hash:
        # Content unchanged — update check timestamp only
        await programs.update_many(
            {"source_url": url},
            {"$set": {"last_checked_at": datetime.now(timezone.utc)}}
        )
        return False

    # Content has changed — extraction should be triggered
    return True
