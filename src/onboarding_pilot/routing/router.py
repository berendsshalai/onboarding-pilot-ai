from __future__ import annotations

from typing import Any

from onboarding_pilot.exceptions import ConfigurationError
from onboarding_pilot.models import Recipient
from onboarding_pilot.routing.strategies import render_recipient_template
from onboarding_pilot.rules.evaluator import evaluate_condition


def _expand(entry: Any, groups: dict[str, list[str]], values: dict[str, Any]) -> list[str]:
    if isinstance(entry, str):
        return [render_recipient_template(entry, values)]
    if isinstance(entry, dict) and "group" in entry:
        return list(groups.get(entry["group"], []))
    if isinstance(entry, dict) and "email" in entry:
        return [render_recipient_template(str(entry["email"]), values)]
    raise ConfigurationError("unsupported routing recipient entry")


def _collect(
    spec: dict[str, Any], groups: dict[str, list[str]], values: dict[str, Any]
) -> dict[str, list[str]]:
    output: dict[str, list[str]] = {"to": [], "cc": [], "bcc": []}
    for bucket in output:
        for entry in spec.get(bucket, []):
            output[bucket].extend(_expand(entry, groups, values))
    return output


def route_message(
    routing: dict[str, Any], values: dict[str, Any], safety: dict[str, Any]
) -> dict[str, tuple[Recipient, ...]]:
    groups = routing.get("recipient_groups", {})
    selected: dict[str, list[str]] | None = None
    for rule in routing.get("rules", []):
        if evaluate_condition(rule.get("when"), values):
            selected = _collect(rule, groups, values)
            break
    if selected is None:
        selected = _collect(routing.get("default", routing), groups, values)

    allowed_domains = set(safety.get("allowed_recipient_domains", []))
    max_recipients = int(safety.get("maximum_recipients_per_message", 5))
    recipients: dict[str, list[Recipient]] = {"to": [], "cc": [], "bcc": []}
    seen: set[str] = set()
    for bucket, addresses in selected.items():
        for address in addresses:
            address = str(address).strip()
            if not address or address in seen:
                continue
            domain = address.rsplit("@", 1)[-1]
            if allowed_domains and domain not in allowed_domains:
                raise ConfigurationError("recipient domain is not allowed")
            recipients[bucket].append(Recipient(address, recipient_type=bucket))
            seen.add(address)
    if sum(len(items) for items in recipients.values()) > max_recipients:
        raise ConfigurationError("recipient count exceeds safety limit")
    if not any(recipients.values()):
        raise ConfigurationError("workflow did not resolve any recipients")
    return {key: tuple(value) for key, value in recipients.items()}
