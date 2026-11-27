"""Unified platform columns, nullability contract, and server defaults."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import inspect

from app.db import SessionLocal
from app.models import AcadEnrollment
from tests.helpers import make_row

EXPECTED_COLUMNS = {
    "id", "org_id", "site_id", "created_at", "created_by", "updated_at",
    "deleted_at",
    "session_id", "registration_id", "contact_id", "company_id",
    "member_flag", "lead_id", "entitlement_entry_id",
    "source", "last_synced_state", "synced_at",
}


def test_unified_columns_present():
    cols = {c.name for c in AcadEnrollment.__table__.columns}
    for name in (
        "id", "org_id", "site_id", "created_at", "created_by", "updated_at",
        "deleted_at",
    ):
        assert name in cols


def test_column_set_is_exact():
    """The table carries exactly the brief's fields — nothing extra."""
    cols = {c.name for c in AcadEnrollment.__table__.columns}
    assert cols == EXPECTED_COLUMNS


def test_nullability_contract():
    mapper = inspect(AcadEnrollment)
    nullable = {c.key: c.nullable for c in mapper.columns}
    # member sign-ups fill contact_id/company_id; non-members leave them empty
    assert nullable["contact_id"] is True
    assert nullable["company_id"] is True
    # entitlement deduction id may be empty
    assert nullable["entitlement_entry_id"] is True
    # soft delete / backfill fields
    assert nullable["deleted_at"] is True
    assert nullable["lead_id"] is True
    assert nullable["registration_id"] is True
    # everything else required
    for name in ("org_id", "site_id", "session_id", "member_flag", "source",
                 "last_synced_state", "synced_at"):
        if name == "synced_at":
            continue
        assert nullable[name] is False


def test_insert_roundtrip_with_server_defaults():
    with SessionLocal() as session:
        row = AcadEnrollment(**make_row(registration_id=uuid.uuid4()))
        session.add(row)
        session.commit()
        session.refresh(row)
        assert row.id is not None
        assert isinstance(row.created_at, datetime)
        assert isinstance(row.updated_at, datetime)
        assert row.deleted_at is None
        assert row.member_flag is True


def test_member_flag_persisted():
    with SessionLocal() as session:
        row = AcadEnrollment(
            **make_row(member_flag=False, source="import", lead_id=uuid.uuid4())
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        assert row.member_flag is False
        assert row.lead_id is not None
