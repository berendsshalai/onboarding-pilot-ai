from __future__ import annotations

from typing import Any

from onboarding_pilot.rules.operators import compare


def evaluate_condition(condition: dict[str, Any] | None, values: dict[str, Any]) -> bool:
    if not condition:
        return True
    if "all" in condition:
        return all(evaluate_condition(item, values) for item in condition["all"])
    if "any" in condition:
        return any(evaluate_condition(item, values) for item in condition["any"])
    if "not" in condition:
        return not evaluate_condition(condition["not"], values)
    return compare(condition["operator"], values.get(condition["field"]), condition.get("value"))
