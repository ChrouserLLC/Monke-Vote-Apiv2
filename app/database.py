"""
database.py - SQLAlchemy engine, session factory, and Base declaration.
"""

import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Vercel's writable temp dir for SQLite fallback
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:////tmp/monke_vote.db")

# Neon (and most hosted Postgres) gives a URL starting with "postgres://"
# SQLAlchemy requires "postgresql://" — fix it if needed
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Build connect_args
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
else:
    # For Neon / any Postgres with SSL
    connect_args = {
        "sslmode": "require",
        "connect_timeout": 10,
    }

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,   # drops stale connections automatically
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
