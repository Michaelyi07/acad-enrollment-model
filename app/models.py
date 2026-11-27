"""acad_enrollment — college-side extension table for course enrollments.

The registration / review / waitlist workflow itself lives in the activity
module and is reused from there (never duplicated). This table only records
college-side facts about the same enrollment; see README.md for the full
field mapping between this table and the activity module's registration
fields.

No personal contact data (phone numbers, e-mail addresses, postal
addresses, chat handles) is stored in this table by design.
"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    MetaData,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class EnrollmentSource(enum.Enum):
    """Where the college enrollment record came from."""

    MINI = "mini"      # member mini-program self-service
    STAFF = "staff"    # reported by staff on behalf of a member
    IMPORT = "import"  # bulk import


class LastSyncedState(enum.Enum):
    """Snapshot of the activity-module registration status.

    Used only for list filtering; the activity module stays the source of
    truth for the actual registration state.
    """

    REGISTERED = "registered"
    WAITLISTED = "waitlisted"
    PENDING_REVIEW = "pending_review"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    CHECKED_IN = "checked_in"
    NO_SHOW = "no_show"


SOURCE_VALUES = tuple(e.value for e in EnrollmentSource)
LAST_SYNCED_STATE_VALUES = tuple(e.value for e in LastSyncedState)


class AcadEnrollment(Base):
    """College-side extension record for one activity-module registration."""

    __tablename__ = "acad_enrollment"

    # --- unified platform columns (every business table carries these) ---
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), onupdate=func.now(),
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # --- college extension fields ---
    # Course period id. The course-period table (acad_session) belongs to a
    # separate work order, so no database-level FK is created here yet; the
    # connection point is documented in README.md.
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Activity-module registration record id, unique. Nullable: rows are
    # created before the activity-module record id is backfilled, and
    # PostgreSQL unique constraints ignore NULLs.
    registration_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    # Filled for member sign-ups; empty for non-members.
    contact_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    company_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    # Whether the contact was a valid member at the time of registration.
    member_flag: Mapped[bool] = mapped_column(Boolean, nullable=False)
    # Backfilled after a non-member registration is written into the
    # investment-lead module.
    lead_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    # Entitlement deduction ledger id; may be empty.
    entitlement_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    last_synced_state: Mapped[str] = mapped_column(String(20), nullable=False)
    synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("registration_id", name="uq_acad_enrollment_registration_id"),
        Index("ix_acad_enrollment_session_state", "session_id", "last_synced_state"),
        Index("ix_acad_enrollment_contact_id", "contact_id"),
        Index(
            "uq_acad_enrollment_session_contact_active",
            "session_id",
            "contact_id",
            unique=True,
            postgresql_where=text(
                "last_synced_state <> 'cancelled' AND deleted_at IS NULL"
            ),
        ),
        CheckConstraint(
            "source IN ('mini', 'staff', 'import')",
            name="ck_acad_enrollment_source",
        ),
        CheckConstraint(
            "last_synced_state IN ('registered', 'waitlisted', 'pending_review', "
            "'rejected', 'cancelled', 'checked_in', 'no_show')",
            name="ck_acad_enrollment_last_synced_state",
        ),
    )
