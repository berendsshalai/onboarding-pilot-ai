import json
import logging
import smtplib
import sys
from datetime import date, timedelta
from decimal import Decimal

import pytest
from openpyxl import Workbook

from onboarding_pilot.adapters.registry import source_adapter, transport_adapter
from onboarding_pilot.adapters.sources.csv_source import CsvSource
from onboarding_pilot.adapters.sources.excel_source import ExcelSource
from onboarding_pilot.adapters.sources.google_sheets_source import GoogleSheetsSource
from onboarding_pilot.adapters.sources.mapping import convert_value, map_headers
from onboarding_pilot.adapters.transports.outlook_transport import OutlookTransport
from onboarding_pilot.adapters.transports.smtp_transport import SmtpTransport
from onboarding_pilot.cli import main
from onboarding_pilot.delivery.retry import RetryPolicy
from onboarding_pilot.delivery.safety import validate_delivery_safety
from onboarding_pilot.exceptions import (
    ConfigurationError,
    DeliverySafetyError,
    RecordValidationError,
)
from onboarding_pilot.logging import configure_logging, hash_identifier
from onboarding_pilot.models import Message, Recipient
from onboarding_pilot.rules.operators import compare
from onboarding_pilot.state.memory_backend import MemoryStateBackend
from onboarding_pilot.state.sqlite_backend import SQLiteStateBackend


def test_registry_rejects_unknown_adapters():
    with pytest.raises(ConfigurationError):
        source_adapter("unknown")
    with pytest.raises(ConfigurationError):
        transport_adapter("unknown")


def test_csv_source_reads_records(tmp_path):
    path = tmp_path / "records.csv"
    path.write_text("ID,Email\n1,one@example.invalid\n", encoding="utf-8")
    source = CsvSource(
        {"path": "records.csv"},
        {
            "fields": {
                "record_id": {"headers": ["ID"]},
                "email": {"headers": ["Email"], "type": "email"},
            }
        },
        tmp_path,
    )
    records = list(source.fetch_records())
    assert records[0].values["email"] == "one@example.invalid"


def test_excel_source_reads_records(tmp_path):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["ID", "Email"])
    sheet.append(["1", "one@example.invalid"])
    path = tmp_path / "records.xlsx"
    workbook.save(path)
    source = ExcelSource(
        {"path": "records.xlsx"},
        {
            "fields": {
                "record_id": {"headers": ["ID"]},
                "email": {"headers": ["Email"], "type": "email"},
            }
        },
        tmp_path,
    )
    assert list(source.fetch_records())[0].values["email"] == "one@example.invalid"


def test_google_source_requires_environment(monkeypatch, tmp_path):
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    source = GoogleSheetsSource({"spreadsheet_id": "x", "range": "A:B"}, {"fields": {}}, tmp_path)
    with pytest.raises(ConfigurationError):
        list(source.fetch_records())


def test_more_mapping_conversions():
    assert convert_value("1", "boolean") is True
    assert convert_value("2026-01-01", "date").isoformat() == "2026-01-01"
    assert convert_value("2026-01-01T10:00:00", "datetime").hour == 10
    assert convert_value("a,b", "list") == ["a", "b"]
    assert convert_value("1.5", "decimal") == Decimal("1.5")
    with pytest.raises(RecordValidationError):
        convert_value("x", "unknown")
    with pytest.raises(RecordValidationError):
        map_headers(
            {"Email": "a@example.invalid", "Other": "b@example.invalid"},
            {
                "fields": {
                    "email": {
                        "headers": ["Email", "Other"],
                        "type": "email",
                    }
                }
            },
        )


def test_memory_backend_and_retry_policy():
    from onboarding_pilot.models import Record

    record = Record.from_values("1", {"x": "y"})
    backend = MemoryStateBackend()
    assert not backend.has_processed("wf", record)
    backend.mark_processed("wf", record, "mock")
    assert backend.has_processed("wf", record)
    assert RetryPolicy(max_attempts=2).should_retry(1)
    assert not RetryPolicy(max_attempts=2).should_retry(2)


def test_delivery_safety_blocks_live_transport():
    message = Message("Hi", "Body", None, (Recipient("a@example.invalid"),))
    with pytest.raises(DeliverySafetyError):
        validate_delivery_safety(message, "smtp", {"live_enabled": False})


def test_delivery_safety_blocks_recipient_limit():
    message = Message(
        "Hi",
        "Body",
        None,
        (Recipient("a@example.invalid"), Recipient("b@example.invalid")),
    )
    with pytest.raises(DeliverySafetyError):
        validate_delivery_safety(
            message,
            "mock",
            {"live_enabled": False, "maximum_recipients_per_message": 1},
        )


def test_smtp_transport_with_mocked_client(monkeypatch):
    calls = []

    class FakeSmtp:
        def __init__(self, host, port):
            calls.append((host, port))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            calls.append("starttls")

        def login(self, username, password):
            calls.append(("login", username, bool(password)))

        def send_message(self, message):
            calls.append(("send", message["To"]))

    monkeypatch.setenv("SMTP_HOST", "smtp.example.invalid")
    monkeypatch.setenv("SMTP_FROM", "sender@example.invalid")
    monkeypatch.setenv("SMTP_USERNAME", "user")
    monkeypatch.setenv("SMTP_PASSWORD", "password")
    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    assert (
        SmtpTransport().send(Message("Hi", "Body", None, (Recipient("a@example.invalid"),))).success
    )
    assert ("send", "a@example.invalid") in calls


def test_outlook_transport_import_failure(monkeypatch):
    monkeypatch.setitem(sys.modules, "win32com", None)
    with pytest.raises(ConfigurationError):
        OutlookTransport().send(Message("Hi", "Body", None, (Recipient("a@example.invalid"),)))


def test_models_reject_header_injection():
    with pytest.raises(RecordValidationError):
        Recipient("bad\n@example.invalid")
    with pytest.raises(RecordValidationError):
        Message("Bad\nSubject", "Body", None, (Recipient("a@example.invalid"),))
    with pytest.raises(RecordValidationError):
        Message("Bad", "Body", None, (Recipient("a@example.invalid"),), reply_to="bad")
    with pytest.raises(RecordValidationError):
        Message(
            "Bad",
            "Body",
            None,
            (Recipient("a@example.invalid"),),
            headers={"Bad Header": "value"},
        )


def test_operator_matrix():
    assert compare("not_equals", "a", "b")
    assert compare("not_contains", "abc", "z")
    assert compare("starts_with", "abc", "a")
    assert compare("ends_with", "abc", "c")
    assert compare("greater_than_or_equal", 2, 2)
    assert compare("less_than", 1, 2)
    assert compare("is_empty", "")
    assert compare("is_not_empty", "x")
    assert compare("in", "a", ["a"])
    assert compare("not_in", "b", ["a"])
    assert compare("before", date.today() - timedelta(days=1), date.today())
    assert compare("after", date.today(), date.today() - timedelta(days=1))
    with pytest.raises(ValueError):
        compare("unknown", "a", "b")


def test_logging_helpers(capsys):
    logger = configure_logging(json_logs=True, level=logging.INFO)
    logger.info("processed", extra={"workflow_id": "wf", "recipient_count": 1})
    assert hash_identifier("abc")
    assert "workflow_id" in capsys.readouterr().err


def test_cli_run_replay_and_migrate(tmp_path):
    assert main(["run", "examples/event-confirmations/workflow.yml", "--once"]) == 0
    assert (
        main(
            [
                "replay",
                "examples/event-confirmations/workflow.yml",
                "--event-id",
                "event-1",
                "--reason",
                "audit test",
            ]
        )
        == 0
    )
    legacy = tmp_path / "legacy.json"
    legacy.write_text(
        json.dumps({"processed_rows": [{"fingerprint": "abc", "email_send_status": "mock"}]}),
        encoding="utf-8",
    )
    assert (
        main(
            [
                "migrate-state",
                "--from-json",
                str(legacy),
                "--to-sqlite",
                str(tmp_path / "state.db"),
            ]
        )
        == 0
    )


def test_sqlite_json_migration_counts(tmp_path):
    legacy = tmp_path / "legacy.json"
    legacy.write_text(json.dumps({"processed_rows": [{"fingerprint": "abc"}]}), encoding="utf-8")
    assert SQLiteStateBackend(tmp_path / "state.db").migrate_json(legacy) == {"processed_rows": 1}
