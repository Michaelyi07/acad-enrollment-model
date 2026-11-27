"""create acad_enrollment

Revision ID: 0001
Revises:
Create Date: 2026-11-27
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "acad_enrollment",
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("registration_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("contact_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("company_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("member_flag", sa.Boolean(), nullable=False),
        sa.Column("lead_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("entitlement_entry_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source", sa.String(length=20), nullable=False),
        sa.Column("last_synced_state", sa.String(length=20), nullable=False),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_acad_enrollment")),
        sa.UniqueConstraint(
            "registration_id", name="uq_acad_enrollment_registration_id"
        ),
        sa.CheckConstraint(
            "source IN ('mini', 'staff', 'import')",
            name="ck_acad_enrollment_source",
        ),
        sa.CheckConstraint(
            "last_synced_state IN ('registered', 'waitlisted', 'pending_review', "
            "'rejected', 'cancelled', 'checked_in', 'no_show')",
            name="ck_acad_enrollment_last_synced_state",
        ),
    )
    op.create_index(
        "ix_acad_enrollment_session_state",
        "acad_enrollment",
        ["session_id", "last_synced_state"],
        unique=False,
    )
    op.create_index(
        "ix_acad_enrollment_contact_id",
        "acad_enrollment",
        ["contact_id"],
        unique=False,
    )
    op.create_index(
        "uq_acad_enrollment_session_contact_active",
        "acad_enrollment",
        ["session_id", "contact_id"],
        unique=True,
        postgresql_where=sa.text(
            "last_synced_state <> 'cancelled' AND deleted_at IS NULL"
        ),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_acad_enrollment_session_contact_active", table_name="acad_enrollment"
    )
    op.drop_index("ix_acad_enrollment_contact_id", table_name="acad_enrollment")
    op.drop_index(
        "ix_acad_enrollment_session_state", table_name="acad_enrollment"
    )
    op.drop_table("acad_enrollment")
