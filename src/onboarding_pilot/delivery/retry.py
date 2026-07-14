from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    backoff_seconds: int = 30

    def should_retry(self, attempts: int) -> bool:
        return attempts < self.max_attempts
