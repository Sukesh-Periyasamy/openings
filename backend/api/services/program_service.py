"""Program service for fetching individual program records from MongoDB."""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument

from backend.api.db.connection import get_database

# Default verification object for records that don't have one
_DEFAULT_VERIFICATION = {
    "verified": False,
    "verified_by": None,
    "verified_at": None,
    "overall_confidence": 0.0,
}


def _ensure_extended_fields(document: dict) -> dict:
    """Ensure source_evidence, verification, and extraction_version fields exist.

    For old records that don't have these fields, adds them with null/default values
    to maintain backward compatibility.

    Args:
        document: The program document dict.

    Returns:
        The document with extended fields guaranteed to be present.
    """
    if "source_evidence" not in document:
        document["source_evidence"] = None
    if "verification" not in document:
        document["verification"] = dict(_DEFAULT_VERIFICATION)
    if "extraction_version" not in document:
        document["extraction_version"] = None
    return document


async def get_program_by_id(program_id: str) -> Optional[dict]:
    """Fetch a single program document by its MongoDB ObjectId string.

    Args:
        program_id: The string representation of the program's ObjectId.

    Returns:
        The program document as a dict with '_id' converted to string,
        or None if the ID is invalid or no matching document exists.
    """
    try:
        oid = ObjectId(program_id)
    except (InvalidId, TypeError):
        return None

    db = get_database()
    document = await db["programs"].find_one({"_id": oid})

    if document is None:
        return None

    # Convert ObjectId fields to strings for JSON serialization
    document["_id"] = str(document["_id"])
    if "university_id" in document and isinstance(document["university_id"], ObjectId):
        document["university_id"] = str(document["university_id"])

    # Ensure extended fields are present with defaults for old records
    _ensure_extended_fields(document)

    return document


async def verify_program(program_id: str, verified_by: str) -> Optional[dict]:
    """Atomically mark a program record as verified.

    Sets verified=True, verified_by, and verified_at in a single atomic update.

    Args:
        program_id: The string representation of the program's ObjectId.
        verified_by: Identifier of the operator performing verification.

    Returns:
        The updated program document, or None if the ID is invalid or not found.
    """
    try:
        oid = ObjectId(program_id)
    except (InvalidId, TypeError):
        return None

    db = get_database()
    now = datetime.now(timezone.utc)

    result = await db["programs"].find_one_and_update(
        {"_id": oid},
        {
            "$set": {
                "verification.verified": True,
                "verification.verified_by": verified_by,
                "verification.verified_at": now,
            }
        },
        return_document=ReturnDocument.AFTER,
    )

    if result is None:
        return None

    # Convert ObjectId fields to strings for JSON serialization
    result["_id"] = str(result["_id"])
    if "university_id" in result and isinstance(result["university_id"], ObjectId):
        result["university_id"] = str(result["university_id"])

    # Ensure extended fields are present
    _ensure_extended_fields(result)

    return result
