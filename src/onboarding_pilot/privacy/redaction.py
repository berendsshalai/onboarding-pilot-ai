from __future__ import annotations

import re
from typing import Any


def mask_email(value: str) -> str:
    if "@" not in value:
        return "***"
    local, domain = value.split("@", 1)
    return f"{local[:1]}***@{domain}"


def mask_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) < 4:
        return "***"
    return f"***{digits[-4:]}"


def redact_mapping(values: dict[str, Any], sensitive_fields: set[str]) -> dict[str, Any]:
    return {
        key: ("[redacted]" if key in sensitive_fields else value) for key, value in values.items()
    }
