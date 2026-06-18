"""
main.py - FastAPI application factory.

Responsibilities:
  - Create and configure the FastAPI app instance
  - Register CORS middleware (Unity WebGL + Quest need permissive origins)
  - Register routers
  - Create DB tables on startup
  - Expose a health-check endpoint
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routers import polls, admin

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan (replaces deprecated @app.on_event("startup"))
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create all tables before the first request, then yield."""
    logger.info("Creating database tables if they don't exist...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database ready.")
    yield
    # Cleanup (if needed) goes here
    logger.info("Shutting down.")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Monke Vote API",
    description=(
        "Backend voting/prediction system for the Gorilla Tag fan game. "
        "Consumed by MonkeVoteController.cs in the Unity client."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",       # Swagger UI
    redoc_url="/redoc",     # ReDoc
)


# ---------------------------------------------------------------------------
# CORS
# Unity WebGL builds run from a browser, Quest runs locally — allow all in dev.
# In production, replace "*" with your actual origin(s).
# ---------------------------------------------------------------------------

ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "*",  # dev default; override in prod e.g. "https://your-game.com"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(polls.router)
app.include_router(admin.router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health", tags=["meta"], summary="Health check")
async def health():
    """Simple liveness probe. Returns 200 when the service is up."""
    from sqlalchemy import text
    import os
    db_url = os.getenv("DATABASE_URL", "NOT SET")
    # Mask password for safety
    try:
        from urllib.parse import urlparse
        parsed = urlparse(db_url)
        db_display = f"{parsed.scheme}://***@{parsed.hostname}{parsed.path}"
    except Exception:
        db_display = db_url[:20] + "..."

    db_ok = False
    db_error = None
    try:
        from app.database import engine
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception as e:
        db_error = str(e)

    return {
        "status": "ok",
        "service": "monke-vote-api",
        "database_url_set": os.getenv("DATABASE_URL") is not None,
        "database_url": db_display,
        "database_connected": db_ok,
        "database_error": db_error,
    }


@app.get("/", tags=["meta"], include_in_schema=False)
async def root():
    return {"message": "Monke Vote API is running. See /docs for the API reference."}
