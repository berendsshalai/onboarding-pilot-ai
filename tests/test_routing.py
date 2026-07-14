import pytest

from onboarding_pilot.exceptions import ConfigurationError
from onboarding_pilot.routing import route_message


def test_conditional_group_routing_and_deduplication():
    routing = {
        "recipient_groups": {"review": ["review@example.invalid", "review@example.invalid"]},
        "rules": [
            {
                "when": {"field": "priority", "operator": "equals", "value": "High"},
                "to": [{"group": "review"}],
            }
        ],
        "default": {"to": ["fallback@example.invalid"]},
    }
    result = route_message(
        routing,
        {"priority": "High"},
        {"allowed_recipient_domains": ["example.invalid"], "maximum_recipients_per_message": 5},
    )
    assert [item.email for item in result["to"]] == ["review@example.invalid"]


def test_domain_allowlist_blocks_recipient():
    with pytest.raises(ConfigurationError):
        route_message(
            {"default": {"to": ["person@example.com"]}},
            {},
            {"allowed_recipient_domains": ["example.invalid"]},
        )
