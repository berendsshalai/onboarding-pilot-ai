from __future__ import annotations

import hashlib
import json
import logging
from typing import Any


def hash_identifier(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def configure_logging(json_logs: bool = False, level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger("onboarding_pilot")
    logger.handlers.clear()
    logger.setLevel(level)
    handler = logging.StreamHandler()
    handler.setFormatter(
        JsonFormatter() if json_logs else logging.Formatter("%(levelname)s %(message)s")
    )
    logger.addHandler(handler)
    return logger


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
        }
        for key in (
            "workflow_id",
            "run_id",
            "record_key_hash",
            "message_id",
            "status",
            "recipient_count",
            "transport",
            "attempt_number",
            "duration_ms",
            "error_code",
        ):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload, sort_keys=True)
