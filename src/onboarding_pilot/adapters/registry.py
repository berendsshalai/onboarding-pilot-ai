from __future__ import annotations

from onboarding_pilot.adapters.sources.csv_source import CsvSource
from onboarding_pilot.adapters.sources.excel_source import ExcelSource
from onboarding_pilot.adapters.sources.google_sheets_source import GoogleSheetsSource
from onboarding_pilot.adapters.sources.json_source import JsonSource
from onboarding_pilot.adapters.transports.filesystem_transport import FilesystemTransport
from onboarding_pilot.adapters.transports.mock_transport import MockTransport
from onboarding_pilot.adapters.transports.outlook_transport import OutlookTransport
from onboarding_pilot.adapters.transports.smtp_transport import SmtpTransport
from onboarding_pilot.exceptions import ConfigurationError

SOURCE_ADAPTERS = {
    "json": JsonSource,
    "csv": CsvSource,
    "excel": ExcelSource,
    "google_sheets": GoogleSheetsSource,
}

TRANSPORT_ADAPTERS = {
    "mock": MockTransport,
    "filesystem": FilesystemTransport,
    "smtp": SmtpTransport,
    "outlook": OutlookTransport,
}


def source_adapter(name: str):
    try:
        return SOURCE_ADAPTERS[name]
    except KeyError as exc:
        raise ConfigurationError(f"unknown source adapter: {name}") from exc


def transport_adapter(name: str):
    try:
        return TRANSPORT_ADAPTERS[name]
    except KeyError as exc:
        raise ConfigurationError(f"unknown transport adapter: {name}") from exc
