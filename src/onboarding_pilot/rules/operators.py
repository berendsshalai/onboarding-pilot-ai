from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any


def _date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def compare(operator: str, left: Any, right: Any = None) -> bool:
    if operator == "equals":
        return left == right
    if operator == "not_equals":
        return left != right
    if operator == "contains":
        return str(right) in str(left)
    if operator == "not_contains":
        return str(right) not in str(left)
    if operator == "starts_with":
        return str(left).startswith(str(right))
    if operator == "ends_with":
        return str(left).endswith(str(right))
    if operator == "greater_than":
        return left > right
    if operator == "greater_than_or_equal":
        return left >= right
    if operator == "less_than":
        return left < right
    if operator == "less_than_or_equal":
        return left <= right
    if operator == "is_empty":
        return left in {None, ""}
    if operator == "is_not_empty":
        return left not in {None, ""}
    if operator == "in":
        return left in right
    if operator == "not_in":
        return left not in right
    if operator == "matches_regex":
        pattern = str(right)
        if len(pattern) > 200 or len(str(left)) > 2000:
            return False
        return re.search(pattern, str(left)) is not None
    if operator == "before":
        return _date(left) < _date(right)
    if operator == "after":
        return _date(left) > _date(right)
    if operator == "days_since":
        return (date.today() - _date(left)).days >= int(right)
    raise ValueError(f"unsupported operator: {operator}")
