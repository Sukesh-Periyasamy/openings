"""Program detail and verification endpoints for the Global Admission Intelligence API."""

from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException

from backend.api.services.program_service import get_program_by_id, verify_program

router = APIRouter()


class VerifyRequest(BaseModel):
    """Request body for the program verification endpoint."""

    verified_by: str = Field(..., min_length=1, description="Identifier of the operator performing verification")


@router.get("/program/{program_id}")
async def get_program(program_id: str):
    """Retrieve a full program record by its ID.

    Returns the program document including source_evidence, verification,
    and extraction_version fields. Old records without these fields will
    have them populated with null/default values.

    Args:
        program_id: The MongoDB ObjectId string of the program.

    Returns:
        The full program document as JSON.

    Raises:
        HTTPException: 404 if the program ID is invalid or not found.
    """
    program = await get_program_by_id(program_id)

    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")

    return program


@router.patch("/program/{program_id}/verify")
async def verify_program_endpoint(program_id: str, body: VerifyRequest):
    """Mark a program record as verified by an operator.

    Atomically updates verified=True, verified_by, and verified_at fields.

    Args:
        program_id: The MongoDB ObjectId string of the program.
        body: Request body containing verified_by identifier.

    Returns:
        The updated program document as JSON.

    Raises:
        HTTPException: 404 if the program ID is invalid or not found.
    """
    updated = await verify_program(program_id, body.verified_by)

    if updated is None:
        raise HTTPException(status_code=404, detail="Program not found")

    return updated
