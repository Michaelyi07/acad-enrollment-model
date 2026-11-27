"""The brief explicitly states this table does NOT store phone numbers or
other personal contact information — enforced as a regression test."""
from __future__ import annotations

from app.models import AcadEnrollment

FORBIDDEN_FRAGMENTS = (
    "phone",
    "mobile",
    "email",
    "mail",
    "wechat",
    "weixin",
    "address",
    "nickname",
    "real_name",
)


def test_no_personal_contact_columns():
    cols = [c.name for c in AcadEnrollment.__table__.columns]
    for col in cols:
        for fragment in FORBIDDEN_FRAGMENTS:
            assert fragment not in col, (
                f"column {col!r} looks like personal contact data "
                f"(matched {fragment!r})"
            )
