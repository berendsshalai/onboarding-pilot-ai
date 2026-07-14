from __future__ import annotations

import logging
import time

from config.settings import Settings
from src.closest_store import ClosestStoreLookup
from src.email_builder import build_recruitment_email
from src.email_sender import EmailSender
from src.excel_reader import RecipientWorkbook
from src.google_sheets_client import GoogleSheetsClient
from src.row_mapper import is_blank_row, map_candidate_row
from src.state_manager import StateManager


class RecruitmentMonitor:
    def __init__(self, settings: Settings, logger: logging.Logger):
        self.settings = settings
        self.logger = logger
        self.workbook = RecipientWorkbook(settings.recipient_workbook)
        self.state = StateManager(settings.state_file)
        self.sheets_client = GoogleSheetsClient(settings)
        self.email_sender = EmailSender(settings, logger)

    def validate_startup(self) -> None:
        self.settings.data_dir.mkdir(parents=True, exist_ok=True)
        self.settings.log_dir.mkdir(parents=True, exist_ok=True)
        self.state.load()

        self.workbook.validate_sheets(
            [self.settings.recipient_sheet, self.settings.suburb_store_sheet]
        )
        recipients = self.workbook.read_recipients(self.settings.recipient_sheet)
        if not recipients:
            raise ValueError("Recipient directory has no valid email addresses.")
        effective_recipients = self._effective_recipients(recipients)
        if not effective_recipients:
            raise ValueError("No valid effective email recipients configured.")
        if self.settings.recipient_override_emails:
            self.logger.warning(
                "Recipient override active. Emails will only go to: %s",
                ", ".join(effective_recipients),
            )

        suburb_map = self.workbook.read_suburb_store_map(
            self.settings.suburb_store_sheet
        )
        if not suburb_map:
            raise ValueError("Suburb_ClosestStore has no suburb rows in columns A-D.")

        if not self.settings.google_credentials.exists():
            if self.settings.dry_run and self.settings.mock_google_sheet_json:
                self.logger.warning(
                    "Google credentials missing, using MOCK_GOOGLE_SHEET_JSON in dry run."
                )
            else:
                raise FileNotFoundError(
                    "Google credentials file not found: "
                    f"{self.settings.google_credentials}"
                )

        self.logger.info("Startup validation completed.")

    def run_forever(self) -> None:
        self.validate_startup()
        self.logger.info(
            "Recruitment monitor started. Poll interval: %s seconds. Dry run: %s",
            self.settings.poll_interval_seconds,
            self.settings.dry_run,
        )
        while True:
            self.run_cycle()
            time.sleep(self.settings.poll_interval_seconds)

    def run_cycle(self) -> None:
        self.logger.info("Starting monitor cycle.")
        try:
            recipients = self.workbook.read_recipients(self.settings.recipient_sheet)
            recipients = self._effective_recipients(recipients)
            suburb_map = self.workbook.read_suburb_store_map(
                self.settings.suburb_store_sheet
            )
            closest_store_lookup = ClosestStoreLookup(suburb_map)
            rows = self.sheets_client.fetch_candidate_rows()
        except Exception as exc:
            self.logger.exception("Cycle setup/read failed; will retry next cycle: %s", exc)
            return

        candidates = [
            map_candidate_row(row["row_number"], row["values"])
            for row in rows
            if not is_blank_row(row["values"])
        ]

        if (
            self.settings.baseline_existing_rows_on_first_run
            and not self.state.has_records()
            and candidates
        ):
            self.state.record_baseline(candidates)
            self.logger.warning(
                    "First-run baseline active. Marked %s existing intake rows as baseline without emailing. Future new rows will be emailed.",
                len(candidates),
            )
            return

        new_rows = 0
        for candidate in candidates:
            if self.state.is_processed(candidate, dry_run=self.settings.dry_run):
                continue
            if not candidate.can_be_emailed:
                self.state.record_attempt(candidate, "skipped_not_authorised")
                self.logger.warning(
                    "Skipped candidate row because work authorisation answer is No: row=%s name=%s surname=%s email=%s",
                    candidate.row_number,
                    candidate.name,
                    candidate.surname,
                    candidate.email,
                )
                continue

            new_rows += 1
            self.logger.info(
                "New candidate row detected: row=%s name=%s surname=%s email=%s",
                candidate.row_number,
                candidate.name,
                candidate.surname,
                candidate.email,
            )

            closest_store = closest_store_lookup.lookup(
                candidate.submitted_suburb,
                candidate.preferred_brand,
            )
            if not closest_store.matched:
                self.logger.warning(closest_store.display_value)

            email = build_recruitment_email(
                candidate,
                closest_store,
                recipients,
                self.settings.html_email_template,
                self.settings.html_email_footer_image,
            )
            result = self.email_sender.send(email)
            if result.success:
                self.state.record_attempt(candidate, result.status)
                self.logger.info(
                    "Email processed successfully: row=%s status=%s",
                    candidate.row_number,
                    result.status,
                )
            else:
                self.state.record_attempt(candidate, result.status, result.error)
                self.logger.error(
                    "Email failed: row=%s error=%s",
                    candidate.row_number,
                    result.error,
                )

        self.logger.info("Monitor cycle completed. New rows processed: %s", new_rows)

    def _effective_recipients(self, workbook_recipients: list[str]) -> list[str]:
        if self.settings.recipient_override_emails:
            return self.settings.recipient_override_emails
        return workbook_recipients
