"""Search service for building MongoDB text search queries with filter conditions.

Combines full-text search ($text) with filter conditions (country, degree_type,
ielts_max, gre_required, tuition_min, tuition_max) as a conjunction (AND).
Results are sorted by text relevance score.
"""

from typing import Any, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import ExecutionTimeout

from backend.api.db.connection import get_database


def build_search_query(
    q: Optional[str] = None,
    country: Optional[str] = None,
    degree: Optional[str] = None,
    ielts_max: Optional[float] = None,
    gre_required: Optional[bool] = None,
    tuition_min: Optional[float] = None,
    tuition_max: Optional[float] = None,
) -> dict[str, Any]:
    """Build a MongoDB query combining text search with filter conditions.

    All active filters are applied as a conjunction (AND). Text search uses
    MongoDB's $text operator on indexed fields.

    Args:
        q: Text search query string.
        country: Exact match on country field.
        degree: Exact match on degree_type field.
        ielts_max: Maximum IELTS score filter (programs with ielts_score <= value).
        gre_required: Filter by GRE requirement (True/False).
        tuition_min: Minimum tuition fee amount.
        tuition_max: Maximum tuition fee amount.

    Returns:
        A MongoDB query document dict.
    """
    query: dict[str, Any] = {}

    # Text search condition
    if q:
        query["$text"] = {"$search": q}

    # Exact match filters
    if country:
        query["country"] = country

    if degree:
        query["degree_type"] = degree

    # Range filters
    if ielts_max is not None:
        query["requirements.ielts_score"] = {"$lte": ielts_max}

    if gre_required is not None:
        query["requirements.gre_required"] = gre_required

    # Tuition fee range filter
    if tuition_min is not None or tuition_max is not None:
        tuition_filter: dict[str, Any] = {}
        if tuition_min is not None:
            tuition_filter["$gte"] = tuition_min
        if tuition_max is not None:
            tuition_filter["$lte"] = tuition_max
        query["finance.tuition_fee.amount"] = tuition_filter

    return query


async def search_programs(
    q: Optional[str] = None,
    country: Optional[str] = None,
    degree: Optional[str] = None,
    ielts_max: Optional[float] = None,
    gre_required: Optional[bool] = None,
    tuition_min: Optional[float] = None,
    tuition_max: Optional[float] = None,
    db: Optional[AsyncIOMotorDatabase] = None,
) -> dict[str, Any]:
    """Execute a search query against the programs collection.

    Builds a combined text search + filter query, executes it with a 2000ms
    timeout, and returns matching ProgramRecords sorted by text relevance score.

    Args:
        q: Text search query string.
        country: Exact match on country field.
        degree: Exact match on degree_type field.
        ielts_max: Maximum IELTS score filter.
        gre_required: Filter by GRE requirement.
        tuition_min: Minimum tuition fee amount.
        tuition_max: Maximum tuition fee amount.
        db: Optional database instance (uses default if not provided).

    Returns:
        Dict with 'results' (list of program documents) and 'count' (int).

    Raises:
        ExecutionTimeout: If the query exceeds the 2000ms timeout.
    """
    if db is None:
        db = get_database()

    query = build_search_query(
        q=q,
        country=country,
        degree=degree,
        ielts_max=ielts_max,
        gre_required=gre_required,
        tuition_min=tuition_min,
        tuition_max=tuition_max,
    )

    collection = db["programs"]

    # Build projection and sort based on whether text search is active
    if q:
        # Include text score for relevance sorting
        projection = {"score": {"$meta": "textScore"}}
        sort = [("score", {"$meta": "textScore"})]
    else:
        projection = None
        sort = [("university_name", 1), ("program_name", 1)]

    # Execute query with 2000ms timeout
    cursor = collection.find(query, projection).sort(sort).max_time_ms(2000)

    results = await cursor.to_list(length=None)

    # Remove the text score from results before returning
    for result in results:
        result.pop("score", None)

    # Get count with same query and timeout
    count = await collection.count_documents(query, maxTimeMS=2000)

    return {"results": results, "count": count}
