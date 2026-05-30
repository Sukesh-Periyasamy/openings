"""MongoDB connection management using Motor async driver.

Provides async connection lifecycle management for the FastAPI application.
Uses the MONGODB_URI environment variable for connection configuration.
"""

import os
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

# Module-level client and database references
_client: Optional[AsyncIOMotorClient] = None
_database: Optional[AsyncIOMotorDatabase] = None

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("MONGODB_DATABASE", "admission_intelligence")


async def connect_to_mongodb() -> None:
    """Initialize the MongoDB connection.

    Reads MONGODB_URI from environment variables and establishes
    an async connection using Motor. Should be called during app startup.
    """
    global _client, _database
    _client = AsyncIOMotorClient(MONGODB_URI)
    _database = _client[DATABASE_NAME]


async def close_mongodb_connection() -> None:
    """Close the MongoDB connection.

    Should be called during app shutdown to cleanly release resources.
    """
    global _client, _database
    if _client is not None:
        _client.close()
        _client = None
        _database = None


def get_database() -> AsyncIOMotorDatabase:
    """Get the active database instance.

    Returns:
        The Motor async database instance.

    Raises:
        RuntimeError: If called before connect_to_mongodb().
    """
    if _database is None:
        raise RuntimeError(
            "Database not initialized. Call connect_to_mongodb() first."
        )
    return _database


def get_client() -> AsyncIOMotorClient:
    """Get the active Motor client instance.

    Returns:
        The Motor async client instance.

    Raises:
        RuntimeError: If called before connect_to_mongodb().
    """
    if _client is None:
        raise RuntimeError(
            "Database client not initialized. Call connect_to_mongodb() first."
        )
    return _client
