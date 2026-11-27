"""Database engine wiring. The URL is read only from the environment."""
from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def _database_url() -> str:
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://postgres@127.0.0.1:5433/acad_enrollment_test",
    )
    return url


engine = create_engine(_database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
