"""Health check endpoint for the Global Admission Intelligence Platform API."""

from datetime import datetime, timezone

from fastapi import APIRouter

from backend.api.db.connection import get_database

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    """Return service health status including database connectivity.

    Returns:
        dict with status, db_connected boolean, and ISO timestamp.
    """
    db_connected = False
    try:
        db = get_database()
        # Ping the database to verify connectivity
        await db.command("ping")
        db_connected = True
    except Exception:
        db_connected = False

    return {
        "status": "ok",
        "db_connected": db_connected,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
