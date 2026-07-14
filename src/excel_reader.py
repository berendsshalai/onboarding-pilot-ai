from __future__ import annotations

import json
import re
from pathlib import Path

from openpyxl import load_workbook


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _cell_text(value: object) -> str:
    return "" if value is None else str(value).strip()


class RecipientWorkbook:
    def __init__(self, workbook_path: Path):
        self.workbook_path = Path(workbook_path)

    def validate_exists(self) -> None:
        if not self.workbook_path.exists():
            raise FileNotFoundError(f"Recipient directory not found: {self.workbook_path}")

    def _is_json_directory(self) -> bool:
        return self.workbook_path.suffix.casefold() == ".json"

    def _read_json_directory(self) -> dict:
        self.validate_exists()
        return json.loads(self.workbook_path.read_text(encoding="utf-8"))

    def validate_sheets(self, required_sheets: list[str]) -> None:
        self.validate_exists()
        if self._is_json_directory():
            directory = self._read_json_directory()
            missing = [sheet for sheet in required_sheets if sheet not in directory]
            if missing:
                raise ValueError(f"Missing required recipient directory section(s): {', '.join(missing)}")
            return
        wb = load_workbook(self.workbook_path, read_only=True, data_only=True)
        try:
            missing = [sheet for sheet in required_sheets if sheet not in wb.sheetnames]
            if missing:
                raise ValueError(f"Missing required workbook sheet(s): {', '.join(missing)}")
        finally:
            wb.close()

    def read_recipients(self, sheet_name: str) -> list[str]:
        self.validate_sheets([sheet_name])
        if self._is_json_directory():
            values = self._read_json_directory().get(sheet_name, [])
            return [str(value).strip() for value in values if EMAIL_RE.match(str(value).strip())]
        wb = load_workbook(self.workbook_path, read_only=True, data_only=True)
        try:
            ws = wb[sheet_name]
            emails: list[str] = []
            for row_number, (value,) in enumerate(
                ws.iter_rows(min_col=1, max_col=1, values_only=True), start=1
            ):
                text = _cell_text(value)
                if not text:
                    continue
                if row_number == 1 and not EMAIL_RE.match(text):
                    continue
                if EMAIL_RE.match(text):
                    emails.append(text)
            return emails
        finally:
            wb.close()

    def read_suburb_store_map(self, sheet_name: str) -> dict[str, tuple[str, str, str]]:
        self.validate_sheets([sheet_name])
        if self._is_json_directory():
            rows = self._read_json_directory().get(sheet_name, {})
            return {
                str(area): tuple(str(value).strip() for value in stores[:3])  # type: ignore[return-value]
                for area, stores in rows.items()
                if area and isinstance(stores, list)
            }
        wb = load_workbook(self.workbook_path, read_only=True, data_only=True)
        try:
            ws = wb[sheet_name]
            mapping: dict[str, tuple[str, str, str]] = {}
            for row_number, row in enumerate(
                ws.iter_rows(min_col=1, max_col=4, values_only=True), start=1
            ):
                suburb = _cell_text(row[0])
                stores = tuple(_cell_text(value) for value in row[1:4])
                if row_number == 1 and suburb.lower() in {"suburb", "area"}:
                    continue
                if suburb:
                    mapping[suburb] = stores  # type: ignore[assignment]
            return mapping
        finally:
            wb.close()
