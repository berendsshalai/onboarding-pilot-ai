from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from onboarding_pilot.adapters.sources.mapping import map_headers
from onboarding_pilot.models import Record


class JsonSource:
    def __init__(self, options: dict[str, Any], mapping: dict[str, Any], root: Path):
        self.path = root / options["path"]
        self.mapping = mapping

    def fetch_records(self) -> Iterable[Record]:
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        rows = payload.get("records", payload) if isinstance(payload, dict) else payload
        for index, row in enumerate(rows, start=1):
            values = map_headers(row, self.mapping)
            source_id = str(row.get("record_id") or row.get("id") or index)
            fingerprint_fields = self.mapping.get("fingerprint_fields")
            yield Record.from_values(source_id, values, fingerprint_fields, {"row_number": index})
