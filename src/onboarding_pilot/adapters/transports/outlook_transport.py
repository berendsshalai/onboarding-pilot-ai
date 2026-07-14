from __future__ import annotations

from onboarding_pilot.adapters.transports.base import DeliveryResult
from onboarding_pilot.exceptions import ConfigurationError
from onboarding_pilot.models import Message


class OutlookTransport:
    def __init__(self, options: dict[str, object] | None = None):
        self.options = options or {}

    def send(self, message: Message) -> DeliveryResult:
        try:
            import win32com.client
        except ImportError as exc:
            raise ConfigurationError(
                "outlook transport requires Windows and the outlook extra"
            ) from exc
        outlook = win32com.client.Dispatch("Outlook.Application")
        item = outlook.CreateItem(0)
        item.To = "; ".join(recipient.email for recipient in message.to)
        item.Subject = message.subject
        item.HTMLBody = message.html_body or message.text_body
        item.Send()
        return DeliveryResult(True, "outlook")
