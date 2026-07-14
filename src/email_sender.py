from __future__ import annotations

import logging
import mimetypes
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from config.settings import Settings
from src.email_builder import BuiltEmail


@dataclass(frozen=True)
class EmailSendResult:
    success: bool
    status: str
    error: str | None = None


class EmailSender:
    def __init__(self, settings: Settings, logger: logging.Logger):
        self.settings = settings
        self.logger = logger

    def send(self, email: BuiltEmail) -> EmailSendResult:
        if self.settings.dry_run:
            rendered = (
                "\n----- DRY RUN EMAIL -----\n"
                f"To: {', '.join(email.recipients)}\n"
                f"Subject: {email.subject}\n\n"
                f"{email.html_body or email.body}\n"
                "----- END DRY RUN EMAIL -----"
            )
            print(rendered)
            self.logger.info(rendered)
            return EmailSendResult(success=True, status="dry_run")

        if self.settings.email_method == "outlook":
            return self._send_outlook(email)
        if self.settings.email_method == "smtp":
            return self._send_smtp(email)
        if self.settings.email_method == "mock":
            self.logger.info("Mock email method selected; no message was sent.")
            return EmailSendResult(success=True, status="mock")
        return EmailSendResult(
            success=False,
            status="failure",
            error=f"Unsupported EMAIL_METHOD: {self.settings.email_method}",
        )

    def _send_outlook(self, email: BuiltEmail) -> EmailSendResult:
        try:
            import win32com.client  # type: ignore

            outlook = win32com.client.Dispatch("Outlook.Application")
            message = outlook.CreateItem(0)
            message.To = "; ".join(email.recipients)
            message.Subject = email.subject
            if email.html_body:
                message.HTMLBody = email.html_body
                self._add_outlook_inline_images(message, email)
            else:
                message.Body = email.body
            message.Send()
            return EmailSendResult(success=True, status="success")
        except Exception as exc:  # pragma: no cover - depends on Windows Outlook
            return EmailSendResult(success=False, status="failure", error=str(exc))

    def _send_smtp(self, email: BuiltEmail) -> EmailSendResult:
        try:
            if not self.settings.smtp_from:
                raise ValueError("SMTP_FROM is required when EMAIL_METHOD=smtp")

            message = EmailMessage()
            message["From"] = self.settings.smtp_from
            message["To"] = ", ".join(email.recipients)
            message["Subject"] = email.subject
            message.set_content(email.body)
            if email.html_body:
                message.add_alternative(email.html_body, subtype="html")
                html_part = message.get_payload()[-1]
                for content_id, image_path in (email.inline_images or {}).items():
                    maintype, subtype = self._image_mime_type(image_path)
                    html_part.add_related(
                        image_path.read_bytes(),
                        maintype=maintype,
                        subtype=subtype,
                        cid=f"<{content_id}>",
                        filename=image_path.name,
                    )

            with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port) as smtp:
                smtp.starttls()
                if self.settings.smtp_username:
                    smtp.login(self.settings.smtp_username, self.settings.smtp_password)
                smtp.send_message(message)
            return EmailSendResult(success=True, status="success")
        except Exception as exc:
            return EmailSendResult(success=False, status="failure", error=str(exc))

    def _image_mime_type(self, image_path):
        content_type, _encoding = mimetypes.guess_type(str(image_path))
        if not content_type or not content_type.startswith("image/"):
            return "image", "jpeg"
        maintype, subtype = content_type.split("/", 1)
        return maintype, subtype

    def _add_outlook_inline_images(self, message, email: BuiltEmail) -> None:
        for content_id, image_path in (email.inline_images or {}).items():
            attachment = message.Attachments.Add(str(image_path))
            property_accessor = attachment.PropertyAccessor
            property_accessor.SetProperty(
                "http://schemas.microsoft.com/mapi/proptag/0x3712001F",
                content_id,
            )
