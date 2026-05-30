"""Snapshot storage for scraped page content.

Stores raw HTML and markdown conversions of scraped pages in a dedicated
"snapshots" collection. Deduplicates by comparing SHA-256 content hashes
to avoid storing identical page content multiple times.
"""

import hashlib
from datetime import datetime, timezone
from typing import Optional


async def store_snapshot(
    url: str,
    raw_html: str,
    markdown: str,
    db,
) -> Optional[str]:
    """Store a page snapshot if content has changed.

    Computes SHA-256 of raw_html. If hash matches the most recent
    snapshot for this URL, skips storage and returns None.
    Otherwise, inserts a new snapshot document.

    Args:
        url: The page URL.
        raw_html: The raw HTML content.
        markdown: The markdown conversion.
        db: Motor database instance.

    Returns:
        The inserted snapshot _id as string, or None if deduplicated.
    """
    content_hash = hashlib.sha256(raw_html.encode("utf-8")).hexdigest()

    # Query the most recent snapshot for this URL
    latest = await db.snapshots.find_one(
        {"url": url},
        sort=[("scraped_at", -1)],
    )

    # Deduplicate: if hash matches, skip storage
    if latest and latest.get("content_hash") == content_hash:
        return None

    # Insert new snapshot document
    document = {
        "url": url,
        "content_hash": content_hash,
        "raw_html": raw_html,
        "markdown": markdown,
        "scraped_at": datetime.now(timezone.utc),
    }

    result = await db.snapshots.insert_one(document)
    return str(result.inserted_id)


async def get_latest_snapshot(url: str, db) -> Optional[dict]:
    """Retrieve the most recent snapshot for a URL.

    Args:
        url: The page URL.
        db: Motor database instance.

    Returns:
        The snapshot document dict, or None if no snapshot exists.
    """
    snapshot = await db.snapshots.find_one(
        {"url": url},
        sort=[("scraped_at", -1)],
    )
    return snapshot
