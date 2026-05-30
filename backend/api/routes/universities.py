"""Universities endpoint for the Global Admission Intelligence Platform API."""

from fastapi import APIRouter

from backend.api.db.connection import get_database

router = APIRouter()


@router.get("/universities")
async def get_universities() -> dict:
    """Return all monitored university records.

    Queries the universities collection and returns all documents
    with ObjectId converted to string for the _id field.

    Returns:
        dict with universities list containing all University records.
    """
    db = get_database()
    cursor = db["universities"].find()
    universities = []
    async for doc in cursor:
        doc["_id"] = str(doc["_id"])
        universities.append(doc)
    return {"universities": universities}
