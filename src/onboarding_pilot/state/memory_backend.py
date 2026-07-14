from __future__ import annotations

from onboarding_pilot.models import Record


class MemoryStateBackend:
    def __init__(self) -> None:
        self.records: set[tuple[str, str]] = set()

    def has_processed(self, workflow_id: str, record: Record) -> bool:
        return (workflow_id, record.fingerprint) in self.records

    def mark_processed(self, workflow_id: str, record: Record, status: str) -> None:
        self.records.add((workflow_id, record.fingerprint))
