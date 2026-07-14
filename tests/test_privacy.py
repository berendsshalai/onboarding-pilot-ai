from onboarding_pilot.models import Recipient
from onboarding_pilot.privacy.redaction import mask_email, mask_phone, redact_mapping


def test_redaction_helpers():
    assert mask_email("person@example.invalid") == "p***@example.invalid"
    assert mask_phone("000-000-1234") == "***1234"
    assert redact_mapping({"email": "x", "name": "Alex"}, {"email"})["email"] == "[redacted]"


def test_recipient_repr_masks_email():
    assert "person@example.invalid" not in repr(Recipient("person@example.invalid"))
