"""
database.py - SQLAlchemy engine, session factory, and Base declaration.

Uses SQLite by default (monke_vote.db in the project root).
On Vercel, SQLite writes to /tmp since the filesystem is ephemeral;
swap DATABASE_URL to a real Postgres/MySQL URL for production persistence.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Allow overriding via environment variable for production (e.g. Postgres on Railway/Supabase)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./monke_vote.db")

# SQLite needs check_same_thread=False; ignored for other DBs
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    echo=False,  # Set True for SQL query logging during dev
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


def get_db():
    """
    FastAPI dependency that yields a DB session and closes it after the request.
    Usage: db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
