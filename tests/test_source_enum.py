"""source enum: mini (mini-program self-service), staff (employee reporting),
import (bulk import) — valid values accepted, anything else rejected at the
database level."""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models import SOURCE_VALUES, AcadEnrollment
from tests.helpers import make_row


def test_all_source_values_accepted():
    for source in SOURCE_VALUES:
        with SessionLocal() as session:
            row = AcadEnrollment(**make_row(source=source, session_id=uuid.uuid4()))
            session.add(row)
            session.commit()  # must not raise
            session.refresh(row)
            assert row.source == source


def test_invalid_source_rejected():
    with SessionLocal() as session:
        session.add(AcadEnrollment(**make_row(source="phone")))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
