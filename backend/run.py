"""Entry point for running the FastAPI backend server with uvicorn.

Usage:
    python backend/run.py
    python -m backend.run
"""

import uvicorn


def main():
    """Start the uvicorn server pointing to the FastAPI app."""
    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    main()
