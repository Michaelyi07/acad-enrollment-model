"""last_synced_state: snapshot enum synced from the activity module.
All seven documented values must be accepted verbatim; anything else
rejected at the database level."""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models import LAST_SYNCED_STATE_VALUES, AcadEnrollment
from tests.helpers import make_row


def test_all_snapshot_values_accepted():
    assert LAST_SYNCED_STATE_VALUES == (
        "registered",
        "waitlisted",
        "pending_review",
        "rejected",
        "cancelled",
        "checked_in",
        "no_show",
    )
    for state in LAST_SYNCED_STATE_VALUES:
        with SessionLocal() as session:
            row = AcadEnrollment(
                **make_row(last_synced_state=state, session_id=uuid.uuid4())
            )
            session.add(row)
            session.commit()  # must not raise
            session.refresh(row)
            assert row.last_synced_state == state


def test_invalid_state_rejected():
    with SessionLocal() as session:
        session.add(AcadEnrollment(**make_row(last_synced_state="onboarding")))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
