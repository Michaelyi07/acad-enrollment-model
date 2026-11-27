"""Indexes required by the brief, verified against the live PostgreSQL
catalog (pg_indexes), not against ORM metadata."""
from __future__ import annotations

from sqlalchemy import create_engine, text

from tests.conftest import DATABASE_URL

EXPECTED = {
    "ix_acad_enrollment_session_state": ("session_id", "last_synced_state", False),
    "ix_acad_enrollment_contact_id": ("contact_id", None, False),
    "uq_acad_enrollment_session_contact_active": (
        "session_id", "contact_id", True,
    ),
}


def _index_defs():
    engine = create_engine(DATABASE_URL)
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT indexname, indexdef FROM pg_indexes "
                    "WHERE tablename = 'acad_enrollment'"
                )
            ).fetchall()
    finally:
        engine.dispose()
    return {name: definition for name, definition in rows}


def test_required_indexes_exist():
    defs = _index_defs()
    for name, (col_a, col_b, _unique) in EXPECTED.items():
        assert name in defs, f"missing index {name}; have {sorted(defs)}"
        assert col_a in defs[name]
        if col_b is not None:
            assert col_b in defs[name]


def test_partial_unique_predicate_in_catalog():
    """The WHERE clause of the partial unique index matches the brief:
    last_synced_state <> 'cancelled' AND deleted_at IS NULL.
    (pg_indexes renders casts/parens, e.g. "(last_synced_state)::text <>
    'cancelled'::text" — compare on a compacted form.)"""
    defs = _index_defs()
    d = defs["uq_acad_enrollment_session_contact_active"]
    assert "UNIQUE" in d.upper()
    compact = d.replace("::text", "").replace("(", "").replace(")", "").replace(" ", "")
    assert "last_synced_state<>'cancelled'ANDdeleted_atISNULL" in compact


def test_registration_id_unique_in_catalog():
    defs = _index_defs()
    assert "uq_acad_enrollment_registration_id" in defs
    assert "UNIQUE" in defs["uq_acad_enrollment_registration_id"].upper()
