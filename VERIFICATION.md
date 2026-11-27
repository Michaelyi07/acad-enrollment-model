# VERIFICATION — acad_enrollment

All commands below were actually executed against the database; outputs are
raw captures, not fabricated. Local absolute paths in the raw pytest banner
are masked with `<repo>`; nothing else was altered.

## Environment

- OS: Windows x64, Python 3.13.14
- Database: PostgreSQL 16.9, compiled by Visual C++ build 1943, 64-bit — host 127.0.0.1, port 5433, database `acad_enrollment_test`
- Packages: sqlalchemy 2.1.8 / alembic 1.20.1 / psycopg 3.3.9 / pytest 9.2.0
- Captured: 2026-11-27 20:58:48 (UTC+8)

## 1. Migration: upgrade, zero-drift check, round trip


$ python -m alembic upgrade head

(exit code 0)


$ python -m alembic check
No new upgrade operations detected.
(exit code 0)


$ python -m alembic downgrade base

(exit code 0)


$ python -m alembic upgrade head (round trip)

(exit code 0)


Offline DDL emitted by the migration (alembic --sql, shows the partial unique index verbatim):


$ python -m alembic upgrade head --sql (offline, prints DDL)
BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE TABLE acad_enrollment (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    org_id UUID NOT NULL, 
    site_id UUID NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    created_by UUID, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    deleted_at TIMESTAMP WITH TIME ZONE, 
    session_id UUID NOT NULL, 
    registration_id UUID, 
    contact_id UUID, 
    company_id UUID, 
    member_flag BOOLEAN NOT NULL, 
    lead_id UUID, 
    entitlement_entry_id UUID, 
    source VARCHAR(20) NOT NULL, 
    last_synced_state VARCHAR(20) NOT NULL, 
    synced_at TIMESTAMP WITH TIME ZONE, 
    CONSTRAINT pk_acad_enrollment PRIMARY KEY (id), 
    CONSTRAINT uq_acad_enrollment_registration_id UNIQUE (registration_id), 
    CONSTRAINT ck_ck_acad_enrollment_source CHECK (source IN ('mini', 'staff', 'import')), 
    CONSTRAINT ck_ck_acad_enrollment_last_synced_state CHECK (last_synced_state IN ('registered', 'waitlisted', 'pending_review', 'rejected', 'cancelled', 'checked_in', 'no_show'))
);

CREATE INDEX ix_acad_enrollment_session_state ON acad_enrollment (session_id, last_synced_state);

CREATE INDEX ix_acad_enrollment_contact_id ON acad_enrollment (contact_id);

CREATE UNIQUE INDEX uq_acad_enrollment_session_contact_active ON acad_enrollment (session_id, contact_id) WHERE last_synced_state <> 'cancelled' AND deleted_at IS NULL;

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

COMMIT;
(exit code 0)


## 2. Live SQL checks against PostgreSQL (constraint behavior at the database layer)


$ insert first active row for (session_id, contact_id) -> OK
INSERT 0 1
(exit code 0)


$ second active insert for the same (session_id, contact_id) -> constraint fires, insert rejected
错误:  重复键违反唯一约束"uq_acad_enrollment_session_contact_active"
DETAIL:  键值"(session_id, contact_id)=(11111111-1111-1111-1111-111111111111, 22222222-2222-2222-2222-222222222222)" 已经存在
(exit code 1)


$ set the first row to cancelled -> OK
UPDATE 1
(exit code 0)


$ third insert after cancellation -> OK, slot released
INSERT 0 1
(exit code 0)


$ insert row with registration_id -> OK
INSERT 0 1
(exit code 0)


$ duplicate registration_id -> constraint fires, insert rejected
错误:  重复键违反唯一约束"uq_acad_enrollment_registration_id"
DETAIL:  键值"(registration_id)=(33333333-3333-3333-3333-333333333333)" 已经存在
(exit code 1)


$ invalid source value -> check constraint fires, insert rejected
错误:  关系 "acad_enrollment" 的新列违反了检查约束 "ck_ck_acad_enrollment_source"
DETAIL:  失败, 行包含(20394a46-3ed8-4592-ac61-e7868d340459, 05b2d6de-97d8-4fb0-b297-49eeba04c588, d9b4cbec-b77c-43b8-8fa3-f6cd3e33f5e8, 2026-11-27 20:59:19.232313+08, null, 2026-11-27 20:59:19.232313+08, null, 369b4e22-5a3a-4a2d-86bf-fbcb57028851, null, null, null, t, null, null, fax, registered, null).
(exit code 1)


$ indexes as PostgreSQL sees them (pg_indexes)
indexname                 |                                                                                                    indexdef                                                                                                    
-------------------------------------------+----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 ix_acad_enrollment_contact_id             | CREATE INDEX ix_acad_enrollment_contact_id ON public.acad_enrollment USING btree (contact_id)
 ix_acad_enrollment_session_state          | CREATE INDEX ix_acad_enrollment_session_state ON public.acad_enrollment USING btree (session_id, last_synced_state)
 pk_acad_enrollment                        | CREATE UNIQUE INDEX pk_acad_enrollment ON public.acad_enrollment USING btree (id)
 uq_acad_enrollment_registration_id        | CREATE UNIQUE INDEX uq_acad_enrollment_registration_id ON public.acad_enrollment USING btree (registration_id)
 uq_acad_enrollment_session_contact_active | CREATE UNIQUE INDEX uq_acad_enrollment_session_contact_active ON public.acad_enrollment USING btree (session_id, contact_id) WHERE (((last_synced_state)::text <> 'cancelled'::text) AND (deleted_at IS NULL))
(5 rows)
(exit code 0)


## 3. Full test suite (pytest -v, runs the real Alembic migration chain)


$ python -m pytest -v
============================= test session starts =============================
platform win32 -- Python 3.13.14, pytest-9.2.0, pluggy-1.7.0 -- <repo>
cachedir: .pytest_cache
rootdir: <repo>
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0, platformdirs-4.14.5, asyncio-1.5.0
asyncio: mode=Mode.STRICT, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collecting ... collected 19 items

tests/test_indexes.py::test_required_indexes_exist PASSED                [  5%]
tests/test_indexes.py::test_partial_unique_predicate_in_catalog PASSED   [ 10%]
tests/test_indexes.py::test_registration_id_unique_in_catalog PASSED     [ 15%]
tests/test_last_synced_state_enum.py::test_all_snapshot_values_accepted PASSED [ 21%]
tests/test_last_synced_state_enum.py::test_invalid_state_rejected PASSED [ 26%]
tests/test_model.py::test_unified_columns_present PASSED                 [ 31%]
tests/test_model.py::test_column_set_is_exact PASSED                     [ 36%]
tests/test_model.py::test_nullability_contract PASSED                    [ 42%]
tests/test_model.py::test_insert_roundtrip_with_server_defaults PASSED   [ 47%]
tests/test_model.py::test_member_flag_persisted PASSED                   [ 52%]
tests/test_no_personal_contact_columns.py::test_no_personal_contact_columns PASSED [ 57%]
tests/test_partial_unique.py::test_second_active_insert_fails PASSED     [ 63%]
tests/test_partial_unique.py::test_cancelled_then_reinsert_passes PASSED [ 68%]
tests/test_partial_unique.py::test_soft_deleted_row_does_not_block PASSED [ 73%]
tests/test_partial_unique.py::test_same_contact_in_different_session_ok PASSED [ 78%]
tests/test_registration_id_unique.py::test_duplicate_registration_id_fails PASSED [ 84%]
tests/test_registration_id_unique.py::test_null_registration_id_rows_coexist PASSED [ 89%]
tests/test_source_enum.py::test_all_source_values_accepted PASSED        [ 94%]
tests/test_source_enum.py::test_invalid_source_rejected PASSED           [100%]

============================= 19 passed in 7.98s ==============================
<repo> PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to "function" scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session". Set it to "fixture-scope" to keep the current behavior.

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
(exit code 0)