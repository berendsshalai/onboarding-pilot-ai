import json

from src.row_mapper import column_letter_to_index, map_candidate_row
from src.state_manager import StateManager


def _candidate(name: str = "Jane"):
    row = [""] * 36
    row[column_letter_to_index("D")] = name
    row[column_letter_to_index("E")] = "Doe"
    row[column_letter_to_index("L")] = "jane.doe@example.invalid"
    row[column_letter_to_index("AJ")] = "Yes"
    return map_candidate_row(2, row)


def test_state_manager_creates_state_file_and_records_attempt_atomically(tmp_path):
    state_file = tmp_path / "processed_rows.json"
    manager = StateManager(state_file)
    candidate = _candidate()

    manager.record_attempt(candidate, "success")

    data = json.loads(state_file.read_text(encoding="utf-8"))
    assert len(data["processed_rows"]) == 1
    record = data["processed_rows"][0]
    assert record["google_sheet_row_number"] == 2
    assert record["candidate_name"] == "Jane"
    assert record["candidate_surname"] == "Doe"
    assert record["candidate_email"] == "jane.doe@example.invalid"
    assert record["email_send_status"] == "success"


def test_state_manager_skips_success_in_live_mode_but_not_failed_attempts(tmp_path):
    state_file = tmp_path / "processed_rows.json"
    manager = StateManager(state_file)
    candidate = _candidate()

    manager.record_attempt(candidate, "failure", "SMTP unavailable")
    assert manager.is_processed(candidate, dry_run=False) is False

    manager.record_attempt(candidate, "success")
    assert manager.is_processed(candidate, dry_run=False) is True


def test_state_manager_dry_run_records_do_not_block_live_send(tmp_path):
    state_file = tmp_path / "processed_rows.json"
    manager = StateManager(state_file)
    candidate = _candidate()

    manager.record_attempt(candidate, "dry_run")

    assert manager.is_processed(candidate, dry_run=True) is True
    assert manager.is_processed(candidate, dry_run=False) is False


def test_state_manager_baseline_blocks_live_and_dry_send(tmp_path):
    state_file = tmp_path / "processed_rows.json"
    manager = StateManager(state_file)
    candidate = _candidate()

    assert manager.has_records() is False
    manager.record_baseline([candidate])

    assert manager.has_records() is True
    assert manager.is_processed(candidate, dry_run=True) is True
    assert manager.is_processed(candidate, dry_run=False) is True


def test_state_manager_skipped_not_authorised_blocks_live_send(tmp_path):
    state_file = tmp_path / "processed_rows.json"
    manager = StateManager(state_file)
    candidate = _candidate()

    manager.record_attempt(candidate, "skipped_not_authorised")

    assert manager.is_processed(candidate, dry_run=False) is True


def test_state_manager_same_row_number_with_new_fingerprint_is_not_blocked(tmp_path):
    state_file = tmp_path / "processed_rows.json"
    manager = StateManager(state_file)
    original = _candidate("Jane")
    new_submission_inserted_at_same_row_number = _candidate("Jane Updated")

    manager.record_attempt(original, "success")

    assert original.fingerprint != new_submission_inserted_at_same_row_number.fingerprint
    assert (
        manager.is_processed(new_submission_inserted_at_same_row_number, dry_run=False)
        is False
    )
