"""Row factory shared by uniqueness tests."""
from __future__ import annotations

import uuid


def make_row(**overrides):
    """A fully valid acad_enrollment row; override any field per test."""
    row = {
        "org_id": uuid.uuid4(),
        "site_id": uuid.uuid4(),
        "session_id": uuid.uuid4(),
        "registration_id": None,
        "contact_id": None,
        "company_id": None,
        "member_flag": True,
        "lead_id": None,
        "entitlement_entry_id": None,
        "source": "mini",
        "last_synced_state": "registered",
        "synced_at": None,
    }
    row.update(overrides)
    return row
