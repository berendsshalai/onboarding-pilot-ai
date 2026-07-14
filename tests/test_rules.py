from datetime import date, timedelta

from onboarding_pilot.rules import evaluate_condition


def test_supported_operators_and_nesting():
    values = {
        "status": "Approved",
        "name": "Example",
        "score": 10,
        "date": date.today() - timedelta(days=3),
    }
    assert evaluate_condition(
        {"field": "status", "operator": "equals", "value": "Approved"}, values
    )
    assert evaluate_condition({"field": "name", "operator": "contains", "value": "amp"}, values)
    assert evaluate_condition({"field": "score", "operator": "greater_than", "value": 5}, values)
    assert evaluate_condition(
        {"field": "name", "operator": "matches_regex", "value": "^Ex"}, values
    )
    assert evaluate_condition({"field": "date", "operator": "days_since", "value": 2}, values)
    assert evaluate_condition(
        {"all": [{"field": "status", "operator": "equals", "value": "Approved"}]}, values
    )
    assert evaluate_condition(
        {
            "any": [
                {"field": "status", "operator": "equals", "value": "Other"},
                {"field": "score", "operator": "less_than_or_equal", "value": 10},
            ]
        },
        values,
    )
    assert evaluate_condition(
        {"not": {"field": "status", "operator": "equals", "value": "Denied"}}, values
    )
