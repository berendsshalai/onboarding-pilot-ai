from __future__ import annotations

import os
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from onboarding_pilot.adapters.sources.mapping import map_headers
from onboarding_pilot.exceptions import ConfigurationError
from onboarding_pilot.models import Record


class GoogleSheetsSource:
    def __init__(self, options: dict[str, Any], mapping: dict[str, Any], root: Path):
        self.options = options
        self.mapping = mapping

    def fetch_records(self) -> Iterable[Record]:
        credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        if not credentials_path:
            raise ConfigurationError("GOOGLE_APPLICATION_CREDENTIALS is required for google_sheets")
        try:
            from google.oauth2.service_account import Credentials
            from googleapiclient.discovery import build
        except ImportError as exc:
            raise ConfigurationError("google_sheets source requires the google extra") from exc
        scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
        credentials = Credentials.from_service_account_file(credentials_path, scopes=scopes)
        service = build("sheets", "v4", credentials=credentials, cache_discovery=False)
        result = (
            service.spreadsheets()
            .values()
            .get(
                spreadsheetId=self.options["spreadsheet_id"],
                range=self.options["range"],
                majorDimension="ROWS",
            )
            .execute()
        )
        rows = result.get("values", [])
        if not rows:
            return
        headers = [str(value) for value in rows[0]]
        for index, values in enumerate(rows[1:], start=2):
            row = dict(zip(headers, values, strict=False))
            mapped = map_headers(row, self.mapping)
            yield Record.from_values(
                str(index), mapped, self.mapping.get("fingerprint_fields"), {"row_number": index}
            )
