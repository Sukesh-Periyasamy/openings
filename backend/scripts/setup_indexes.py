"""
MongoDB Index Setup Script

Creates all required indexes for the Global Admission Intelligence Platform:
- Text search indexes on the programs collection
- Filter indexes on the programs collection
- Indexes on the updates collection
- Indexes on the feed collection (including TTL index)
- Indexes on the snapshots collection
- Indexes on the extraction_logs collection

Ensures the following collections exist:
- universities, programs, snapshots, updates, feed, extraction_logs

Usage:
    python backend/scripts/setup_indexes.py

Requires MONGODB_URI environment variable to be set.
"""

import asyncio
import os
import sys

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING, TEXT


async def ensure_collections(db) -> None:
    """Ensure all required collections exist in the database.

    Creates collections if they don't already exist:
    universities, programs, snapshots, updates, feed, extraction_logs
    """
    required_collections = [
        "universities",
        "programs",
        "snapshots",
        "updates",
        "feed",
        "extraction_logs",
    ]

    existing = await db.list_collection_names()
    for collection_name in required_collections:
        if collection_name not in existing:
            await db.create_collection(collection_name)
            print(f"  Created collection: {collection_name}")
        else:
            print(f"  Collection already exists: {collection_name}")


async def create_indexes(mongodb_uri: str, db_name: str = "admission_intelligence") -> None:
    """Create all required MongoDB indexes for the platform."""
    client = AsyncIOMotorClient(mongodb_uri)
    db = client[db_name]

    print(f"Connecting to MongoDB database: {db_name}")

    # --- Ensure all required collections exist ---
    print("Ensuring required collections exist...")
    await ensure_collections(db)

    # --- Programs Collection Indexes ---
    programs = db["programs"]

    # Text search index on searchable fields
    print("Creating text index on programs collection...")
    await programs.create_index(
        [
            ("program_name", TEXT),
            ("university_name", TEXT),
            ("country", TEXT),
            ("department", TEXT),
            ("degree_type", TEXT),
        ],
        name="programs_text_search",
    )

    # Filter indexes for efficient filtering
    print("Creating filter indexes on programs collection...")
    await programs.create_index(
        [("country", ASCENDING)],
        name="programs_country",
    )
    await programs.create_index(
        [("degree_type", ASCENDING)],
        name="programs_degree_type",
    )
    await programs.create_index(
        [("requirements.ielts_score", ASCENDING)],
        name="programs_ielts_score",
    )
    await programs.create_index(
        [("requirements.gre_required", ASCENDING)],
        name="programs_gre_required",
    )
    await programs.create_index(
        [("finance.tuition_fee.amount", ASCENDING)],
        name="programs_tuition_fee_amount",
    )
    await programs.create_index(
        [("university_id", ASCENDING)],
        name="programs_university_id",
    )

    # --- Updates Collection Indexes ---
    updates = db["updates"]

    print("Creating indexes on updates collection...")
    await updates.create_index(
        [("timestamp", DESCENDING)],
        name="updates_timestamp_desc",
    )
    await updates.create_index(
        [("program_id", ASCENDING)],
        name="updates_program_id",
    )

    # --- Feed Collection Indexes ---
    feed = db["feed"]

    print("Creating indexes on feed collection...")
    await feed.create_index(
        [("created_at", DESCENDING)],
        name="feed_created_at_desc",
    )
    # TTL index: automatically removes documents after expires_at
    await feed.create_index(
        [("expires_at", ASCENDING)],
        expireAfterSeconds=0,
        name="feed_expires_at_ttl",
    )

    # --- Snapshots Collection Indexes ---
    snapshots = db["snapshots"]

    print("Creating indexes on snapshots collection...")
    await snapshots.create_index(
        [("url", ASCENDING), ("scraped_at", DESCENDING)],
        name="snapshots_url_scraped_at",
    )

    # --- Extraction Logs Collection Indexes ---
    extraction_logs = db["extraction_logs"]

    print("Creating indexes on extraction_logs collection...")
    await extraction_logs.create_index(
        [("url", ASCENDING), ("timestamp", DESCENDING)],
        name="extraction_logs_url_timestamp",
    )

    print("All indexes created successfully.")
    client.close()


def main() -> None:
    """Entry point for the index setup script."""
    mongodb_uri = os.environ.get("MONGODB_URI")

    if not mongodb_uri:
        print("Error: MONGODB_URI environment variable is not set.")
        print("Usage: MONGODB_URI=mongodb://localhost:27017 python backend/scripts/setup_indexes.py")
        sys.exit(1)

    db_name = os.environ.get("MONGODB_DB_NAME", "admission_intelligence")

    print(f"Setting up indexes for database: {db_name}")
    asyncio.run(create_indexes(mongodb_uri, db_name))


if __name__ == "__main__":
    main()
