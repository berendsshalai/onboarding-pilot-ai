from __future__ import annotations

from onboarding_pilot.exceptions import DeliverySafetyError
from onboarding_pilot.models import Message

LIVE_TRANSPORTS = {"smtp", "outlook"}


def validate_delivery_safety(
    message: Message,
    transport: str,
    safety: dict[str, object],
    live_authorized: bool = False,
) -> None:
    if transport in LIVE_TRANSPORTS and (not safety.get("live_enabled") or not live_authorized):
        raise DeliverySafetyError("live delivery requires workflow safety and CLI authorization")
    limit = int(str(safety.get("maximum_recipients_per_message", 5)))
    if message.recipient_count > limit:
        raise DeliverySafetyError("message exceeds recipient safety limit")
