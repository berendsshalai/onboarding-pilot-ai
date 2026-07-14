from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any


NOT_PROVIDED = "Not provided"

CANDIDATE_COLUMN_MAP = {
    "Potential Hire Name": "D",
    "Surname": "E",
    "Mobile Number (Calls & SMS)": "K",
    "Email Address": "L",
    "Submitted Suburb": "M",
    "Method of Transport to Work": "O",
    "Position(s) Applied For": "Q",
    "Brand(s) Willing to Work For": "R",
    "Preferred Area(s) to Work": "S",
    "Earliest Available Start Date": "T",
    "Shift(s) Willing to Work": "U",
    "Currently Employed": "V",
    "Previous Fast Food Experience": "X",
    "Maximum Hours Available to Work": "AA",
    "Preferred Shift(s)": "AB",
    "CV Link": "AC",
    "Previous Dismissals": "AF",
    "Previous Convictions for Theft or Fraud": "AG",
    "Previously Participated in Related Programme": "AH",
    "Current Employer Warnings or Disciplinary Actions": "AI",
    "Work Authorisation Confirmed": "AJ",
}


def column_letter_to_index(column_letter: str) -> int:
    column = column_letter.strip().upper()
    if not re.fullmatch(r"[A-Z]+", column):
        raise ValueError(f"Invalid column letter: {column_letter!r}")

    index = 0
    for char in column:
        index = index * 26 + (ord(char) - ord("A") + 1)
    return index - 1


def _clean_cell(value: Any) -> str:
    if value is None:
        return NOT_PROVIDED
    text = str(value).strip()
    return text if text else NOT_PROVIDED


def is_blank_row(row_values: list[Any]) -> bool:
    return all(str(value).strip() == "" for value in row_values if value is not None)


def row_fingerprint(row_values: list[Any]) -> str:
    normalized = ["" if value is None else str(value).strip() for value in row_values]
    payload = json.dumps(normalized, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CandidateRow:
    row_number: int
    values: dict[str, str]
    raw_values: list[Any]
    fingerprint: str

    @property
    def name(self) -> str:
        return self.values["Potential Hire Name"]

    @property
    def surname(self) -> str:
        return self.values["Surname"]

    @property
    def email(self) -> str:
        return self.values["Email Address"]

    @property
    def submitted_suburb(self) -> str:
        return self.values["Submitted Suburb"]

    @property
    def preferred_brand(self) -> str:
        return self.values["Brand(s) Willing to Work For"]

    @property
    def legally_authorised(self) -> str:
        return self.values["Work Authorisation Confirmed"]

    @property
    def can_be_emailed(self) -> bool:
        return self.legally_authorised.strip().casefold() != "no"


def map_candidate_row(row_number: int, row_values: list[Any]) -> CandidateRow:
    mapped: dict[str, str] = {}
    for field_name, column_letter in CANDIDATE_COLUMN_MAP.items():
        index = column_letter_to_index(column_letter)
        mapped[field_name] = _clean_cell(row_values[index] if index < len(row_values) else "")

    return CandidateRow(
        row_number=row_number,
        values=mapped,
        raw_values=row_values,
        fingerprint=row_fingerprint(row_values),
    )
