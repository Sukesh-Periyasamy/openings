"""FastAPI application initialization for the Global Admission Intelligence Platform.

Configures CORS middleware, startup/shutdown event handlers for MongoDB,
and includes all route modules.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.db.connection import close_mongodb_connection, connect_to_mongodb
from backend.api.routes.feed import router as feed_router
from backend.api.routes.health import router as health_router
from backend.api.routes.programs import router as programs_router
from backend.api.routes.search import router as search_router
from backend.api.routes.universities import router as universities_router
from backend.api.routes.updates import router as updates_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown lifecycle.

    Connects to MongoDB on startup and closes the connection on shutdown.
    """
    await connect_to_mongodb()
    yield
    await close_mongodb_connection()


app = FastAPI(
    title="Global Admission Intelligence Platform",
    description="API for searching and browsing university admission data worldwide.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware - allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include route modules
app.include_router(health_router)
app.include_router(universities_router)
app.include_router(search_router)
app.include_router(programs_router)
app.include_router(feed_router)
app.include_router(updates_router)
