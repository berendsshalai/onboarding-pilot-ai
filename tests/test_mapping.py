import pytest

from onboarding_pilot.adapters.sources.mapping import detect_headers, map_headers
from onboarding_pilot.exceptions import RecordValidationError


def test_header_aliases_are_case_insensitive():
    mapping = {
        "fields": {"email": {"headers": ["Email Address"], "type": "email", "required": True}}
    }
    assert (
        map_headers({" email address ": "a@example.invalid"}, mapping)["email"]
        == "a@example.invalid"
    )


def test_duplicate_headers_are_rejected():
    with pytest.raises(RecordValidationError):
        detect_headers(["Email", " email "])


def test_missing_required_header_is_rejected():
    with pytest.raises(RecordValidationError):
        map_headers({}, {"fields": {"email": {"headers": ["Email"], "required": True}}})


def test_type_conversion():
    mapping = {"fields": {"count": {"headers": ["Count"], "type": "integer"}}}
    assert map_headers({"Count": "4"}, mapping)["count"] == 4
