from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from onboarding_pilot.configuration import normalize_header
from onboarding_pilot.exceptions import RecordValidationError


def detect_headers(headers: list[str]) -> dict[str, int]:
    seen: dict[str, int] = {}
    for index, header in enumerate(headers):
        normalized = normalize_header(header)
        if normalized in seen:
            raise RecordValidationError(f"duplicate header: {header}")
        seen[normalized] = index
    return seen


def convert_value(value: Any, field_type: str = "string") -> Any:
    if value is None:
        return ""
    if field_type == "string":
        return str(value).strip()
    if field_type == "integer":
        return int(value)
    if field_type == "decimal":
        return Decimal(str(value))
    if field_type == "boolean":
        return str(value).strip().casefold() in {"1", "true", "yes", "y", "on"}
    if field_type == "date":
        return date.fromisoformat(str(value).strip())
    if field_type == "datetime":
        return datetime.fromisoformat(str(value).strip())
    if field_type == "email":
        text = str(value).strip()
        if "@" not in text or "\n" in text or "\r" in text:
            raise RecordValidationError("email field is invalid")
        return text
    if field_type == "list":
        if isinstance(value, list):
            return value
        return [item.strip() for item in str(value).split(",") if item.strip()]
    raise RecordValidationError(f"unsupported field type: {field_type}")


def map_headers(row: dict[str, Any], mapping: dict[str, Any]) -> dict[str, Any]:
    normalized_row = {normalize_header(str(key)): value for key, value in row.items()}
    output: dict[str, Any] = {}
    for field_name, spec in mapping.get("fields", {}).items():
        headers = [field_name, *spec.get("headers", [])]
        matched = [header for header in headers if normalize_header(header) in normalized_row]
        if len(matched) > 1:
            first = normalize_header(matched[0])
            if any(normalize_header(item) != first for item in matched[1:]):
                raise RecordValidationError(f"ambiguous headers for field: {field_name}")
        if not matched:
            if spec.get("required"):
                raise RecordValidationError(f"missing required field: {field_name}")
            output[field_name] = spec.get("default", "")
            continue
        raw_value = normalized_row[normalize_header(matched[0])]
        output[field_name] = convert_value(raw_value, spec.get("type", "string"))
    return output
