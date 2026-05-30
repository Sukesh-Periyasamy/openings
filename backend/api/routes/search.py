"""Search endpoint for the Global Admission Intelligence Platform.

Provides GET /search with text search and filter parameters.
Returns matching ProgramRecords with count, sorted by relevance.
"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pymongo.errors import ExecutionTimeout

from backend.api.services.search_service import search_programs

router = APIRouter()


@router.get("/search")
async def search(
    q: Optional[str] = Query(None, description="Text search query"),
    country: Optional[str] = Query(None, description="Filter by country (exact match)"),
    degree: Optional[str] = Query(None, description="Filter by degree type (exact match)"),
    ielts_max: Optional[float] = Query(None, description="Maximum IELTS score filter"),
    gre_required: Optional[bool] = Query(None, description="Filter by GRE requirement"),
    tuition_min: Optional[float] = Query(None, description="Minimum tuition fee amount"),
    tuition_max: Optional[float] = Query(None, description="Maximum tuition fee amount"),
) -> dict:
    """Search programs with text query and filters.

    Combines MongoDB text search with filter conditions applied as conjunction (AND).
    Results are sorted by text relevance score when a query is provided.

    Returns:
        Dict with 'results' (list of ProgramRecords) and 'count' (int).

    Raises:
        HTTPException 504: If the query exceeds the 2000ms timeout.
    """
    try:
        result = await search_programs(
            q=q,
            country=country,
            degree=degree,
            ielts_max=ielts_max,
            gre_required=gre_required,
            tuition_min=tuition_min,
            tuition_max=tuition_max,
        )
        return result
    except ExecutionTimeout:
        raise HTTPException(
            status_code=504,
            detail="Search query timed out. Please try a simpler query or fewer filters.",
        )
