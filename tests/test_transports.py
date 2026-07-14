from onboarding_pilot.adapters.transports.filesystem_transport import FilesystemTransport
from onboarding_pilot.adapters.transports.mock_transport import MockTransport
from onboarding_pilot.models import Message, Recipient


def _message():
    return Message("Hello", "Text", None, (Recipient("a@example.invalid"),))


def test_mock_transport_does_not_send_body():
    transport = MockTransport()
    result = transport.send(_message())
    assert result.status == "mock"
    assert transport.sent == [{"subject": "Hello", "recipient_count": 1}]


def test_filesystem_transport_writes_eml(tmp_path):
    result = FilesystemTransport({"output_dir": str(tmp_path)}).send(_message())
    assert result.success
    assert list(tmp_path.glob("*.eml"))
