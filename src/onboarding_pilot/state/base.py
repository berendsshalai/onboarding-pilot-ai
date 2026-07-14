from __future__ import annotations

from typing import Protocol

from onboarding_pilot.models import Record


class StateBackend(Protocol):
    def has_processed(self, workflow_id: str, record: Record) -> bool: ...

    def mark_processed(self, workflow_id: str, record: Record, status: str) -> None: ...
