from onboarding_pilot.models import Record
from onboarding_pilot.state.sqlite_backend import SQLiteStateBackend


def test_sqlite_state_idempotency(tmp_path):
    backend = SQLiteStateBackend(tmp_path / "state.db")
    record = Record.from_values("row-1", {"status": "ok"}, ["status"])
    assert not backend.has_processed("wf", record)
    backend.mark_processed("wf", record, "mock")
    assert backend.has_processed("wf", record)


def test_outbox_deduplicates(tmp_path):
    backend = SQLiteStateBackend(tmp_path / "state.db")
    record = Record.from_values("row-1", {"status": "ok"})
    assert backend.enqueue("wf", record, "key")
    assert not backend.enqueue("wf", record, "key")
