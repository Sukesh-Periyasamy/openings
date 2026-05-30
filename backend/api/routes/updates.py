"""Updates route for the Global Admission Intelligence Platform.

Exposes GET /updates endpoint returning update records in reverse
chronological order with limit/offset pagination.
"""

from fastapi import APIRouter, Query

from backend.api.db.connection import get_database
from backend.api.services.feed_service import get_update_records

router = APIRouter()


@router.get("/updates")
async def get_updates(
    limit: int = Query(default=20, ge=1, description="Maximum number of records to return"),
    offset: int = Query(default=0, ge=0, description="Number of records to skip"),
) -> dict:
    """Return update records sorted by timestamp descending.

    Args:
        limit: Maximum number of records to return (default 20).
        offset: Number of records to skip for pagination (default 0).

    Returns:
        Dict with 'items' list of UpdateRecords and 'count' total number of records.
    """
    db = get_database()
    result = await get_update_records(db, limit=limit, offset=offset)
    return result
