from __future__ import annotations

from onboarding_pilot.adapters.transports.base import DeliveryResult
from onboarding_pilot.models import Message


class MockTransport:
    def __init__(self, options: dict[str, object] | None = None):
        self.options = options or {}
        self.sent: list[dict[str, object]] = []

    def send(self, message: Message) -> DeliveryResult:
        self.sent.append({"subject": message.subject, "recipient_count": message.recipient_count})
        return DeliveryResult(True, "mock", "mock-message")
