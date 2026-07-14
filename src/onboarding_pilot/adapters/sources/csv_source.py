from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from onboarding_pilot.adapters.sources.mapping import map_headers
from onboarding_pilot.models import Record


class CsvSource:
    def __init__(self, options: dict[str, Any], mapping: dict[str, Any], root: Path):
        self.path = root / options["path"]
        self.mapping = mapping

    def fetch_records(self) -> Iterable[Record]:
        with self.path.open("r", encoding="utf-8-sig", newline="") as file:
            for index, row in enumerate(csv.DictReader(file), start=1):
                values = map_headers(dict(row), self.mapping)
                yield Record.from_values(
                    str(row.get("record_id") or index),
                    values,
                    self.mapping.get("fingerprint_fields"),
                    {"row_number": index},
                )
