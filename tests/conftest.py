"""Shared fixtures.

Real runtime: PostgreSQL (DATABASE_URL, default local PG16 on port 5433).
No SQLite fallback. The schema is built by running the actual Alembic
migration chain (not metadata.create_all), so tests exercise the real
DDL including the partial unique index.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DATABASE_URL = os.environ.get("DATABASE_URL")

import pytest  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402


def _alembic_config() -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", DATABASE_URL)
    return cfg


@pytest.fixture(scope="session", autouse=True)
def migrated_schema():
    if not DATABASE_URL:
        pytest.fail(
            "DATABASE_URL is not set — configuration is read only from the "
            "environment. Export it first, e.g. "
            "postgresql+psycopg://postgres@127.0.0.1:5433/acad_enrollment_test"
        )
    if not DATABASE_URL.startswith("postgresql"):
        pytest.fail(
            "These tests must run against PostgreSQL "
            f"(got DATABASE_URL={DATABASE_URL!r}); no SQLite fallback."
        )
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS acad_enrollment CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS alembic_version CASCADE"))
        conn.commit()
    engine.dispose()

    # apply the real migration chain
    command.upgrade(_alembic_config(), "head")
    yield
    command.downgrade(_alembic_config(), "base")


@pytest.fixture(autouse=True)
def clean_table(migrated_schema):
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        conn.execute(text("TRUNCATE TABLE acad_enrollment"))
        conn.commit()
    engine.dispose()
    yield
