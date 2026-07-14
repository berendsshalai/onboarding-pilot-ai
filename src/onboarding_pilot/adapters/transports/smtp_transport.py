from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage

from onboarding_pilot.adapters.transports.base import DeliveryResult
from onboarding_pilot.exceptions import ConfigurationError
from onboarding_pilot.models import Message


class SmtpTransport:
    def __init__(self, options: dict[str, object] | None = None):
        self.options = options or {}

    def send(self, message: Message) -> DeliveryResult:
        host = os.getenv("SMTP_HOST")
        sender = os.getenv("SMTP_FROM")
        username = os.getenv("SMTP_USERNAME")
        password = os.getenv("SMTP_PASSWORD")
        if not host or not sender:
            raise ConfigurationError("SMTP_HOST and SMTP_FROM must be present for smtp transport")
        email = EmailMessage()
        email["From"] = sender
        email["To"] = ", ".join(item.email for item in message.to)
        email["Subject"] = message.subject
        email.set_content(message.text_body)
        if message.html_body:
            email.add_alternative(message.html_body, subtype="html")
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587"))) as smtp:
            smtp.starttls()
            if username:
                smtp.login(username, password or "")
            smtp.send_message(email)
        return DeliveryResult(True, "smtp")
