from config.settings import Settings
from src.scheduler import RecruitmentMonitor


def test_recipient_override_replaces_workbook_recipients(tmp_path):
    settings = Settings()
    object.__setattr__(settings, "recipient_override_emails", ["override.user@example.invalid"])
    object.__setattr__(settings, "state_file", tmp_path / "processed_rows.json")

    monitor = RecruitmentMonitor(settings, logger=__import__("logging").getLogger("test"))

    assert monitor._effective_recipients(
        ["first.reviewer@example.invalid", "second.reviewer@example.invalid"]
    ) == ["override.user@example.invalid"]
