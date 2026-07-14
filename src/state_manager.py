from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.row_mapper import CandidateRow


class StateManager:
    def __init__(self, state_file: Path):
        self.state_file = Path(state_file)
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.state_file.exists():
            self._atomic_write({"processed_rows": []})

    def load(self) -> dict[str, Any]:
        try:
            with self.state_file.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError:
            data = {"processed_rows": []}
        data.setdefault("processed_rows", [])
        return data

    def is_processed(self, candidate: CandidateRow, dry_run: bool) -> bool:
        statuses_to_skip = (
            {"success", "dry_run", "baseline", "skipped_not_authorised"}
            if dry_run
            else {"success", "baseline", "skipped_not_authorised"}
        )
        for record in self.load()["processed_rows"]:
            if record.get("email_send_status") not in statuses_to_skip:
                continue
            if record.get("row_fingerprint") == candidate.fingerprint:
                return True
        return False

    def has_records(self) -> bool:
        return bool(self.load()["processed_rows"])

    def record_attempt(
        self,
        candidate: CandidateRow,
        status: str,
        error: str | None = None,
    ) -> None:
        data = self.load()
        data["processed_rows"].append(
            {
                "google_sheet_row_number": candidate.row_number,
                "row_fingerprint": candidate.fingerprint,
                "timestamp_processed": datetime.now(timezone.utc).isoformat(),
                "candidate_name": candidate.name,
                "candidate_surname": candidate.surname,
                "candidate_email": candidate.email,
                "email_send_status": status,
                "error": error,
            }
        )
        self._atomic_write(data)

    def record_baseline(self, candidates: list[CandidateRow]) -> None:
        if not candidates:
            return
        data = self.load()
        timestamp = datetime.now(timezone.utc).isoformat()
        for candidate in candidates:
            data["processed_rows"].append(
                {
                    "google_sheet_row_number": candidate.row_number,
                    "row_fingerprint": candidate.fingerprint,
                    "timestamp_processed": timestamp,
                    "candidate_name": candidate.name,
                    "candidate_surname": candidate.surname,
                    "candidate_email": candidate.email,
                    "email_send_status": "baseline",
                    "error": None,
                }
            )
        self._atomic_write(data)

    def _atomic_write(self, data: dict[str, Any]) -> None:
        temp_file = self.state_file.with_suffix(self.state_file.suffix + ".tmp")
        with temp_file.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
        os.replace(temp_file, self.state_file)
