from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config.settings import Settings


class GoogleSheetsClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    def fetch_candidate_rows(self) -> list[dict[str, Any]]:
        if self.settings.mock_google_sheet_json:
            return self._fetch_mock_rows(self.settings.mock_google_sheet_json)
        return self._fetch_api_rows()

    def _fetch_mock_rows(self, path: Path) -> list[dict[str, Any]]:
        with Path(path).open("r", encoding="utf-8") as file:
            rows = json.load(file)
        return [
            {"row_number": int(row["row_number"]), "values": row["values"]}
            for row in rows
        ]

    def _fetch_api_rows(self) -> list[dict[str, Any]]:
        if not self.settings.google_sheet_id or not self.settings.google_sheet_gid:
            raise ValueError(
                "GOOGLE_SHEET_ID and GOOGLE_SHEET_GID are required when mock mode is disabled."
            )
        import certifi
        import google_auth_httplib2
        import httplib2
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build

        scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
        credentials = Credentials.from_service_account_file(
            self.settings.google_credentials,
            scopes=scopes,
        )
        http = httplib2.Http(
            ca_certs=certifi.where(),
            disable_ssl_certificate_validation=self.settings.google_disable_ssl_verify,
        )
        authorized_http = google_auth_httplib2.AuthorizedHttp(credentials, http=http)
        service = build("sheets", "v4", http=authorized_http, cache_discovery=False)

        spreadsheet = (
            service.spreadsheets()
            .get(spreadsheetId=self.settings.google_sheet_id)
            .execute()
        )
        sheet_title = self._sheet_title_from_gid(spreadsheet)
        result = (
            service.spreadsheets()
            .values()
            .get(
                spreadsheetId=self.settings.google_sheet_id,
                range=f"'{sheet_title}'!A:AJ",
                majorDimension="ROWS",
            )
            .execute()
        )
        rows = result.get("values", [])
        if not rows:
            return []

        # Google Form response sheets use row 1 as the header row.
        return [
            {"row_number": row_number, "values": values}
            for row_number, values in enumerate(rows[1:], start=2)
        ]

    def _sheet_title_from_gid(self, spreadsheet: dict[str, Any]) -> str:
        target_gid = int(self.settings.google_sheet_gid)
        for sheet in spreadsheet.get("sheets", []):
            properties = sheet.get("properties", {})
            if properties.get("sheetId") == target_gid:
                return properties["title"]
        raise ValueError(f"No sheet tab found for gid {self.settings.google_sheet_gid}")
