from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from onboarding_pilot.exceptions import RecordValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SAFE_HEADER_RE = re.compile(r"^[A-Za-z0-9-]+$")


def _reject_newline(value: str, label: str) -> None:
    if "\n" in value or "\r" in value:
        raise RecordValidationError(f"{label} cannot contain newline characters")


def mask_email(value: str) -> str:
    if "@" not in value:
        return "***"
    local, domain = value.split("@", 1)
    return f"{local[:1]}***@{domain}"


def stable_fingerprint(values: Mapping[str, Any], fields: list[str] | None = None) -> str:
    selected = {field: values.get(field) for field in fields} if fields else dict(values)
    payload = json.dumps(selected, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Record:
    source_id: str
    values: dict[str, Any]
    fingerprint: str
    source_metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_values(
        cls,
        source_id: str,
        values: dict[str, Any],
        fingerprint_fields: list[str] | None = None,
        source_metadata: dict[str, Any] | None = None,
    ) -> Record:
        return cls(
            source_id=source_id,
            values=values,
            fingerprint=stable_fingerprint(values, fingerprint_fields),
            source_metadata=source_metadata or {},
        )

    def __repr__(self) -> str:
        return f"Record(source_id={self.source_id!r}, fingerprint={self.fingerprint[:12]}...)"


@dataclass(frozen=True)
class Recipient:
    email: str
    name: str | None = None
    recipient_type: str = "to"

    def __post_init__(self) -> None:
        _reject_newline(self.email, "recipient email")
        if self.name:
            _reject_newline(self.name, "recipient name")
        if not EMAIL_RE.match(self.email):
            raise RecordValidationError("recipient email is invalid")
        if self.recipient_type not in {"to", "cc", "bcc"}:
            raise RecordValidationError("recipient type must be to, cc or bcc")

    def __repr__(self) -> str:
        return (
            f"Recipient(email={mask_email(self.email)!r}, recipient_type={self.recipient_type!r})"
        )


@dataclass(frozen=True)
class Attachment:
    filename: str
    content_type: str
    path: Path


@dataclass(frozen=True)
class Message:
    subject: str
    text_body: str
    html_body: str | None
    to: tuple[Recipient, ...]
    cc: tuple[Recipient, ...] = ()
    bcc: tuple[Recipient, ...] = ()
    reply_to: str | None = None
    attachments: tuple[Attachment, ...] = ()
    headers: Mapping[str, str] = field(default_factory=dict)
    tags: Mapping[str, str] = field(default_factory=dict)
    scheduled_for: datetime | None = None

    def __post_init__(self) -> None:
        _reject_newline(self.subject, "subject")
        if self.reply_to:
            _reject_newline(self.reply_to, "reply-to")
            if not EMAIL_RE.match(self.reply_to):
                raise RecordValidationError("reply-to email is invalid")
        for name, value in self.headers.items():
            _reject_newline(name, "header name")
            _reject_newline(value, "header value")
            if not SAFE_HEADER_RE.match(name):
                raise RecordValidationError("header name contains unsafe characters")
        if not self.to and not self.cc and not self.bcc:
            raise RecordValidationError("message must have at least one recipient")

    @property
    def recipient_count(self) -> int:
        return len(self.to) + len(self.cc) + len(self.bcc)
