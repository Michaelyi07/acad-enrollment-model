"""Interface stub for the activity module (member mini-program v1, S3-MINI).

Per the unified technical agreement, work orders that depend on other work
orders' interfaces consume them through an interface stub first, with the
connection points documented in README.md.

Connection points (where the real gateway plugs in):
- ``RegistrationGateway.get_registration`` — used by the sync job (a
  separate work order) to refresh ``last_synced_state`` / ``synced_at``.
- ``RegistrationGateway.list_registrations`` — used by list filtering that
  joins on the snapshot column.

Replace ``StubRegistrationGateway`` with the real implementation once
S3-MINI lands; the model and migrations do not change.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Protocol

from .models import LastSyncedState


@dataclass(frozen=True)
class RegistrationSnapshot:
    """The slice of an activity-module registration the college needs."""

    registration_id: uuid.UUID
    state: LastSyncedState
    updated_at: datetime


class RegistrationGateway(Protocol):
    def get_registration(
        self, registration_id: uuid.UUID
    ) -> Optional[RegistrationSnapshot]: ...

    def list_registrations(
        self, session_id: uuid.UUID
    ) -> list[RegistrationSnapshot]: ...


class StubRegistrationGateway:
    """Stub-first implementation: returns nothing until S3-MINI is wired in."""

    def get_registration(
        self, registration_id: uuid.UUID
    ) -> Optional[RegistrationSnapshot]:
        return None

    def list_registrations(
        self, session_id: uuid.UUID
    ) -> list[RegistrationSnapshot]:
        return []
