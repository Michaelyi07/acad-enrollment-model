"""AC 1: one uncancelled record per (contact_id, course period).

Partial unique index: UNIQUE (session_id, contact_id)
WHERE last_synced_state <> 'cancelled' AND deleted_at IS NULL.
Enforced in the database, not in the application.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models import AcadEnrollment
from tests.helpers import make_row


def test_second_active_insert_fails():
    """Same contact, same course period, both uncancelled -> 2nd insert fails."""
    session_id = uuid.uuid4()
    contact_id = uuid.uuid4()
    with SessionLocal() as session:
        session.add(AcadEnrollment(**make_row(session_id=session_id, contact_id=contact_id)))
        session.commit()

        session.add(
            AcadEnrollment(
                **make_row(
                    session_id=session_id,
                    contact_id=contact_id,
                    registration_id=uuid.uuid4(),
                )
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_cancelled_then_reinsert_passes():
    """First row set to cancelled -> a new active insert succeeds (AC 1)."""
    session_id = uuid.uuid4()
    contact_id = uuid.uuid4()
    with SessionLocal() as session:
        first = AcadEnrollment(**make_row(session_id=session_id, contact_id=contact_id))
        session.add(first)
        session.commit()

        first.last_synced_state = "cancelled"
        first.synced_at = datetime.now(timezone.utc)
        session.commit()

        second = AcadEnrollment(
            **make_row(session_id=session_id, contact_id=contact_id, source="staff")
        )
        session.add(second)
        session.commit()  # must not raise
        assert second.id is not None


def test_soft_deleted_row_does_not_block():
    """Soft-deleted row (deleted_at set) does not block a new active insert."""
    session_id = uuid.uuid4()
    contact_id = uuid.uuid4()
    with SessionLocal() as session:
        first = AcadEnrollment(**make_row(session_id=session_id, contact_id=contact_id))
        session.add(first)
        session.commit()

        first.deleted_at = datetime.now(timezone.utc)
        session.commit()

        second = AcadEnrollment(**make_row(session_id=session_id, contact_id=contact_id))
        session.add(second)
        session.commit()  # must not raise
        assert second.id is not None


def test_same_contact_in_different_session_ok():
    """The same contact may hold active records in different course periods."""
    contact_id = uuid.uuid4()
    with SessionLocal() as session:
        session.add(AcadEnrollment(**make_row(session_id=uuid.uuid4(), contact_id=contact_id)))
        session.add(AcadEnrollment(**make_row(session_id=uuid.uuid4(), contact_id=contact_id)))
        session.commit()  # must not raise
