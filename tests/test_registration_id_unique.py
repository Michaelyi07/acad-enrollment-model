"""AC 2: registration_id repeated insertion fails (database-level UNIQUE)."""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models import AcadEnrollment
from tests.helpers import make_row


def test_duplicate_registration_id_fails():
    registration_id = uuid.uuid4()
    with SessionLocal() as session:
        session.add(AcadEnrollment(**make_row(registration_id=registration_id)))
        session.commit()

        session.add(
            AcadEnrollment(
                **make_row(registration_id=registration_id, contact_id=uuid.uuid4())
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_null_registration_id_rows_coexist():
    """Rows created before the activity-module id is backfilled have
    registration_id = NULL; PostgreSQL unique constraints ignore NULLs,
    so multiple such rows may coexist (matches the backfill workflow)."""
    with SessionLocal() as session:
        session.add(AcadEnrollment(**make_row()))
        session.add(AcadEnrollment(**make_row(member_flag=False, source="import")))
        session.commit()  # must not raise
