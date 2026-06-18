"""
main.py - FastAPI application factory.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routers import polls, admin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

# Create tables at import time — this works correctly with Mangum on Vercel
# because Mangum does NOT run the lifespan context by default.
try:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created/verified.")
except Exception as exc:
    logger.error("Failed to create database tables: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("App starting.")
    yield
    logger.info("App shutting down.")


app = FastAPI(
    title="Monke Vote API",
    description="Backend voting system for the Gorilla Tag fan game.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(polls.router)
app.include_router(admin.router)


@app.get("/health", tags=["meta"], summary="Health check")
async def health():
    from sqlalchemy import text
    import os
    db_url = os.getenv("DATABASE_URL", "NOT SET")
    try:
        from urllib.parse import urlparse
        parsed = urlparse(db_url)
        db_display = f"{parsed.scheme}://***@{parsed.hostname}{parsed.path}"
    except Exception:
        db_display = db_url[:20] + "..."

    db_ok = False
    db_error = None
    try:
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
