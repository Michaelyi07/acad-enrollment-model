# acad_enrollment — college registration extension table

A single PostgreSQL extension table (`acad_enrollment`) that records
college-side facts about course enrollments. The registration, review and
waitlist workflow itself lives in the **activity module** and is reused from
there — nothing is duplicated. This repository delivers the SQLAlchemy 2
model, the Alembic migration, a uniqueness test suite and the field mapping
documented below.

Stack: Python 3.11+ / SQLAlchemy 2 / Alembic / PostgreSQL 16. No ORM-level
or application-level uniqueness enforcement: every uniqueness rule is a
database constraint, so it holds regardless of which client writes.

## College registration fields vs activity module registration fields

The activity module owns registration, review and waitlist state. The
college table mirrors only a status snapshot and adds college-owned facts:

| `acad_enrollment` field | Activity-module counterpart | Relationship | Semantics |
|---|---|---|---|
| `registration_id` | activity registration record `id` | **mirrored** (unique pointer) | The one activity-module registration this college record extends. Unique across the table; NULL while the activity record is not yet linked. |
| `last_synced_state` | activity registration `status` | **mirrored snapshot** (read-only here) | Copy of the activity-module status, refreshed by the sync job. Used **only for list filtering** — the activity module stays the source of truth. |
| `synced_at` | (none) | college-owned metadata | Timestamp of the last snapshot refresh. |
| `session_id` | course period (`acad_session`, separate work order) | reference | Course period the enrollment belongs to. No database-level FK yet — the course-period table lands with its own work order (see *Integration points*). |
| `contact_id` | member/contact record (member data center) | reference | Filled when a member signs up; empty for non-members. |
| `company_id` | member company record (member data center) | reference | Filled when a member signs up; empty for non-members. |
| `member_flag` | membership validity at sign-up | **college-owned, computed at registration time** | Whether the contact was a valid member *at the moment of registration*; not re-synced later. |
| `lead_id` | investment lead record | reference, backfilled | Filled after a non-member registration is written into the investment-lead module. |
| `entitlement_entry_id` | entitlement deduction ledger entry | reference, nullable | Deduction flow id; may be empty. |
| `source` | (none) | **college-owned** | Acquisition channel: `mini` (mini-program self-service), `staff` (employee reporting), `import` (bulk import). |
| `id`, `org_id`, `site_id`, `created_at`, `created_by`, `updated_at`, `deleted_at` | (platform standard) | unified columns | Every business table carries these; `deleted_at` implements soft delete. |

### Snapshot state values (`last_synced_state`)

| Value | Meaning (activity-module status) |
|---|---|
| `registered` | enrolled in the course period |
| `waitlisted` | on the waiting list |
| `pending_review` | waiting for review |
| `rejected` | review rejected |
| `cancelled` | cancelled by the member/staff |
| `checked_in` | checked in on site |
| `no_show` | registered but did not show up |

**Refresh trigger:** whenever the activity-module registration status
changes, the sync job (separate work order) writes the new value and sets
`synced_at = now()` via the `RegistrationGateway` interface stub
(`app/interfaces.py`). The college table never writes this field itself.

## Uniqueness rules (database-enforced)

1. **One uncancelled record per contact per course period** — partial unique
   index, exactly as specified:

   ```sql
   CREATE UNIQUE INDEX uq_acad_enrollment_session_contact_active
       ON acad_enrollment (session_id, contact_id)
       WHERE last_synced_state <> 'cancelled' AND deleted_at IS NULL;
   ```

   A second active insert for the same `(session_id, contact_id)` raises an
   integrity error; setting the first row to `cancelled` (or soft-deleting
   it) releases the slot and a new insert succeeds.

2. **`registration_id` is unique** — a unique constraint on the column.
   Multiple rows with `registration_id = NULL` may coexist (PostgreSQL
   unique constraints ignore NULLs), which matches the backfill workflow:
   rows are created before the activity-module id is linked.

3. `source` and `last_synced_state` are CHECK-constrained to the documented
   value sets.

### Indexes

| Index | Columns | Purpose |
|---|---|---|
| `ix_acad_enrollment_session_state` | `(session_id, last_synced_state)` | roster/list filtering per course period |
| `ix_acad_enrollment_contact_id` | `(contact_id)` | per-person enrollment history |
| `uq_acad_enrollment_session_contact_active` | `(session_id, contact_id)` WHERE `last_synced_state <> 'cancelled' AND deleted_at IS NULL` | the business rule above |
| `uq_acad_enrollment_registration_id` | `(registration_id)` UNIQUE | one college record per activity registration |

### Privacy

This table stores **no personal contact information** — no phone numbers,
e-mails, addresses or chat handles (enforced by
`tests/test_no_personal_contact_columns.py`). Member contact details stay
in the member data center.

## Project layout

```
app/models.py                 AcadEnrollment model + enums (SQLAlchemy 2)
app/db.py                     engine/session wiring (DATABASE_URL from env)
app/interfaces.py             S3-MINI activity-module interface stub
migrations/versions/0001_*    Alembic migration (table, indexes, checks)
tests/                        uniqueness/model/index test suite
alembic.ini                   migration configuration
pytest.ini
.github/workflows/tests.yml   CI: real PostgreSQL 16 service, alembic + pytest
```

## Run and test

Requirements: Python 3.11+, PostgreSQL 16 reachable through `DATABASE_URL`.

```bash
pip install -r requirements.txt
export DATABASE_URL="postgresql+psycopg://user:pass@host:5432/db"

alembic upgrade head          # apply the migration
alembic downgrade base        # roll back (round-trip verified)
alembic check                 # zero drift between model and migration

pytest -v                     # uniqueness + model + index tests
```

Configuration is read only from environment variables (`DATABASE_URL`).
The tests create their schema by running the real migration chain, and
they fail fast if pointed at anything other than PostgreSQL — there is no
SQLite fallback, so the partial unique index is always exercised by the
real database.

Real command outputs are recorded in [VERIFICATION.md](VERIFICATION.md).

## Integration points

- **Activity module (member mini-program v1, S3-MINI)** — consumed through
  the `RegistrationGateway` protocol in `app/interfaces.py`
  (stub-first per the unified technical agreement). The sync job that
  refreshes `last_synced_state`/`synced_at` is a separate work order; when
  it lands, replace `StubRegistrationGateway` — no model change needed.
- **Course periods** — `session_id` references the course-period table
  (`acad_session`, separate work order). The database-level FK is added by
  that order's migration once the table exists; the column and its index
  are already in place here.
- **Investment leads** — `lead_id` is backfilled from the investment-lead
  module; same stub-first pattern.

## Data

All test data in this repository is fictitious. No real personal or
business information is used anywhere.
