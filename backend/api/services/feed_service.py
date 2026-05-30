"""Feed service for querying feed items and update records.

Provides async functions to retrieve feed items and update records
from MongoDB with pagination support, sorted in reverse chronological order.
"""

from motor.motor_asyncio import AsyncIOMotorDatabase


async def get_feed_items(
    db: AsyncIOMotorDatabase, limit: int = 20, offset: int = 0
) -> dict:
    """Query feed items sorted by created_at descending with pagination.

    Args:
        db: The Motor async database instance.
        limit: Maximum number of items to return (default 20).
        offset: Number of items to skip (default 0).

    Returns:
        Dict with 'items' list and 'count' total number of feed items.
    """
    collection = db["feed"]
    total_count = await collection.count_documents({})
    cursor = (
        collection.find()
        .sort("created_at", -1)
        .skip(offset)
        .limit(limit)
    )
    items = []
    async for doc in cursor:
        doc["_id"] = str(doc["_id"])
        if "program_id" in doc:
            doc["program_id"] = str(doc["program_id"])
        items.append(doc)
    return {"items": items, "count": total_count}


async def get_update_records(
    db: AsyncIOMotorDatabase, limit: int = 20, offset: int = 0
) -> dict:
    """Query update records sorted by timestamp descending with pagination.

    Args:
        db: The Motor async database instance.
        limit: Maximum number of records to return (default 20).
        offset: Number of records to skip (default 0).

    Returns:
        Dict with 'items' list and 'count' total number of update records.
    """
    collection = db["updates"]
    total_count = await collection.count_documents({})
    cursor = (
        collection.find()
        .sort("timestamp", -1)
        .skip(offset)
        .limit(limit)
    )
    items = []
    async for doc in cursor:
        doc["_id"] = str(doc["_id"])
        if "program_id" in doc:
            doc["program_id"] = str(doc["program_id"])
        items.append(doc)
    return {"items": items, "count": total_count}
