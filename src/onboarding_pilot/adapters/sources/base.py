from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from onboarding_pilot.models import Record


class SourceAdapter(Protocol):
    def fetch_records(self) -> Iterable[Record]: ...
