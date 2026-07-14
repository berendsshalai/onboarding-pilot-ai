from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from onboarding_pilot.models import Message


@dataclass(frozen=True)
class DeliveryResult:
    success: bool
    status: str
    message_id: str | None = None
    error_code: str | None = None


class EmailTransport(Protocol):
    def send(self, message: Message) -> DeliveryResult: ...
