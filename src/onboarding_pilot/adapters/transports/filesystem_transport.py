from __future__ import annotations

import hashlib
from email.message import EmailMessage
from pathlib import Path

from onboarding_pilot.adapters.transports.base import DeliveryResult
from onboarding_pilot.models import Message


class FilesystemTransport:
    def __init__(self, options: dict[str, object] | None = None):
        options = options or {}
        self.output_dir = Path(str(options.get("output_dir", "outbox")))
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def send(self, message: Message) -> DeliveryResult:
        email = EmailMessage()
        email["Subject"] = message.subject
        email["To"] = ", ".join(item.email for item in message.to)
        if message.cc:
            email["Cc"] = ", ".join(item.email for item in message.cc)
        email.set_content(message.text_body)
        if message.html_body:
            email.add_alternative(message.html_body, subtype="html")
        digest = hashlib.sha256((message.subject + email["To"]).encode("utf-8")).hexdigest()[:16]
        path = self.output_dir / f"{digest}.eml"
        path.write_text(email.as_string(), encoding="utf-8")
        return DeliveryResult(True, "filesystem", digest)
