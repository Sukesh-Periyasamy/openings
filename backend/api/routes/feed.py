"""Feed route for the Global Admission Intelligence Platform.

Exposes GET /feed endpoint returning feed items in reverse chronological
order with limit/offset pagination.
"""

from fastapi import APIRouter, Query

from backend.api.db.connection import get_database
from backend.api.services.feed_service import get_feed_items

router = APIRouter()


@router.get("/feed")
async def get_feed(
    limit: int = Query(default=20, ge=1, description="Maximum number of items to return"),
    offset: int = Query(default=0, ge=0, description="Number of items to skip"),
) -> dict:
    """Return feed items sorted by created_at descending.

    Args:
        limit: Maximum number of items to return (default 20).
        offset: Number of items to skip for pagination (default 0).

    Returns:
        Dict with 'items' list of FeedItems and 'count' total number of items.
    """
    db = get_database()
    result = await get_feed_items(db, limit=limit, offset=offset)
    return result
