"""
database.py - SQLAlchemy engine, session factory, and Base declaration.

Uses pg8000 as the Postgres driver (pure Python, no binaries = works on Vercel).
"""

import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:////tmp/monke_vote.db")

# Normalize postgres:// -> postgresql+pg8000:// for SQLAlchemy + pg8000
if DATABASE_URL.startswith("postgres://") or DATABASE_URL.startswith("postgresql://"):
    # Strip any params that pg8000 doesn't support
    base = DATABASE_URL.split("?")[0]
    DATABASE_URL = base.replace("postgres://", "postgresql+pg8000://", 1)
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+pg8000://", 1)

if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)
else:
    # pg8000 handles SSL via ssl_context
    import ssl
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    engine = create_engine(
        DATABASE_URL,
        connect_args={"ssl_context": ssl_context},
        pool_pre_ping=True,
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
