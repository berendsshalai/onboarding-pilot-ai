from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from onboarding_pilot.adapters.sources.mapping import map_headers
from onboarding_pilot.exceptions import ConfigurationError
from onboarding_pilot.models import Record


class ExcelSource:
    def __init__(self, options: dict[str, Any], mapping: dict[str, Any], root: Path):
        self.path = root / options["path"]
        self.sheet = options.get("sheet")
        self.mapping = mapping

    def fetch_records(self) -> Iterable[Record]:
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise ConfigurationError("excel source requires the excel extra") from exc
        workbook = load_workbook(self.path, read_only=True, data_only=True)
        try:
            worksheet = workbook[self.sheet] if self.sheet else workbook.active
            rows = list(worksheet.iter_rows(values_only=True))
            if not rows:
                return
            headers = [str(value or "") for value in rows[0]]
            for index, values in enumerate(rows[1:], start=2):
                row = dict(zip(headers, values, strict=False))
                mapped = map_headers(row, self.mapping)
                yield Record.from_values(
                    str(index),
                    mapped,
                    self.mapping.get("fingerprint_fields"),
                    {"row_number": index},
                )
        finally:
            workbook.close()
