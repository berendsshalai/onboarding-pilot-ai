from __future__ import annotations

import hashlib

from onboarding_pilot.models import Message, Record


def message_key(workflow_id: str, record: Record, message: Message) -> str:
    payload = f"{workflow_id}:{record.fingerprint}:{message.subject}:{message.recipient_count}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
