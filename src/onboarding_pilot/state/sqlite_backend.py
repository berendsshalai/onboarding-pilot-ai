from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from onboarding_pilot.logging import hash_identifier
from onboarding_pilot.models import Record


class SQLiteStateBackend:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def _init(self) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                create table if not exists processed_records (
                    workflow_id text not null,
                    record_fingerprint text not null,
                    source_id_hash text not null,
                    status text not null,
                    processed_at text not null,
                    primary key (workflow_id, record_fingerprint)
                )
                """
            )
            conn.execute(
                """
                create table if not exists outbox (
                    id integer primary key autoincrement,
                    workflow_id text not null,
                    record_fingerprint text not null,
                    message_key text not null unique,
                    status text not null,
                    attempts integer not null default 0,
                    last_error_code text,
                    created_at text not null
                )
                """
            )
            conn.execute(
                """
                create table if not exists dead_letters (
                    id integer primary key autoincrement,
                    workflow_id text not null,
                    record_fingerprint text not null,
                    error_code text not null,
                    created_at text not null
                )
                """
            )
        finally:
            conn.close()

    def has_processed(self, workflow_id: str, record: Record) -> bool:
        conn = self._connect()
        try:
            row = conn.execute(
                "select 1 from processed_records where workflow_id=? and record_fingerprint=?",
                (workflow_id, record.fingerprint),
            ).fetchone()
        finally:
            conn.close()
        return row is not None

    def mark_processed(self, workflow_id: str, record: Record, status: str) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                insert or replace into processed_records
                (workflow_id, record_fingerprint, source_id_hash, status, processed_at)
                values (?, ?, ?, ?, ?)
                """,
                (
                    workflow_id,
                    record.fingerprint,
                    hash_identifier(record.source_id),
                    status,
                    datetime.now(UTC).isoformat(),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def enqueue(self, workflow_id: str, record: Record, message_key: str) -> bool:
        try:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    insert into outbox
                    (workflow_id, record_fingerprint, message_key, status, created_at)
                    values (?, ?, ?, ?, ?)
                    """,
                    (
                        workflow_id,
                        record.fingerprint,
                        message_key,
                        "queued",
                        datetime.now(UTC).isoformat(),
                    ),
                )
                conn.commit()
            finally:
                conn.close()
            return True
        except sqlite3.IntegrityError:
            return False

    def migrate_json(self, path: Path) -> dict[str, int]:
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = payload.get("processed_rows", [])
        migrated = 0
        for item in rows:
            fingerprint = str(item.get("fingerprint") or item.get("row_fingerprint") or "")
            if not fingerprint:
                continue
            record = Record(str(item.get("google_sheet_row_number", "legacy")), {}, fingerprint)
            self.mark_processed(
                "legacy-onboarding", record, str(item.get("email_send_status", "unknown"))
            )
            migrated += 1
        return {"processed_rows": migrated}
