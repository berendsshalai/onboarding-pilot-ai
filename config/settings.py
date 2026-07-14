from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # Allows tests/imports before dependencies are installed.
    def load_dotenv(*_args: object, **_kwargs: object) -> bool:
        return False


def _to_bool(value: str | None, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _to_int(value: str | None, default: int) -> int:
    if value is None or value == "":
        return default
    return int(value)


def _to_csv_list(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    project_root: Path = PROJECT_ROOT
    google_sheet_id: str = os.getenv("GOOGLE_SHEET_ID", "")
    google_sheet_gid: str = os.getenv("GOOGLE_SHEET_GID", "")
    google_credentials: Path = Path(
        os.getenv(
            "GOOGLE_APPLICATION_CREDENTIALS",
            str(PROJECT_ROOT / "credentials" / "google-service-account.example.json"),
        )
    )
    google_disable_ssl_verify: bool = _to_bool(
        os.getenv("GOOGLE_DISABLE_SSL_VERIFY"), False
    )
    mock_google_sheet_json: Path | None = (
        Path(os.getenv("MOCK_GOOGLE_SHEET_JSON", PROJECT_ROOT / "samples" / "mock_google_sheet_rows.json"))
    )

    recipient_workbook: Path = Path(
        os.getenv(
            "RECIPIENT_WORKBOOK",
            str(PROJECT_ROOT / "samples" / "recipient_directory.json"),
        )
    )
    recipient_sheet: str = os.getenv("RECIPIENT_SHEET", "Recipients")
    suburb_store_sheet: str = os.getenv("SUBURB_STORE_SHEET", "LocationRouting")
    recipient_override_emails: list[str] = None  # type: ignore[assignment]

    poll_interval_seconds: int = _to_int(os.getenv("POLL_INTERVAL_SECONDS"), 60)
    dry_run: bool = _to_bool(os.getenv("DRY_RUN"), True)
    baseline_existing_rows_on_first_run: bool = _to_bool(
        os.getenv("BASELINE_EXISTING_ROWS_ON_FIRST_RUN"), True
    )

    email_method: str = os.getenv("EMAIL_METHOD", "mock").strip().lower()
    smtp_host: str = os.getenv("SMTP_HOST", "")
    smtp_port: int = _to_int(os.getenv("SMTP_PORT"), 587)
    smtp_username: str = os.getenv("SMTP_USERNAME", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")
    smtp_from: str = os.getenv("SMTP_FROM", "")

    data_dir: Path = PROJECT_ROOT / "data"
    log_dir: Path = PROJECT_ROOT / "data" / "logs"
    state_file: Path = PROJECT_ROOT / "data" / "processed_rows.json"
    html_email_template: Path = Path(
        os.getenv("HTML_EMAIL_TEMPLATE", PROJECT_ROOT / "templates" / "onboarding_email.html")
    )
    html_email_footer_image: Path = Path(os.getenv("HTML_EMAIL_FOOTER_IMAGE", ""))

    def __post_init__(self) -> None:
        override = _to_csv_list(os.getenv("RECIPIENT_OVERRIDE_EMAILS", ""))
        object.__setattr__(self, "recipient_override_emails", override)


settings = Settings()
