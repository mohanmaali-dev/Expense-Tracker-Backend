import logging
import smtplib
from email.message import EmailMessage
from functools import lru_cache

from app.core.config import settings
from app.core.exceptions import AppError

logger = logging.getLogger(__name__)


class EmailService:
    """Send application email through SMTP or print it during local development."""

    def send(self, recipient: str, subject: str, body: str) -> None:
        if settings.email_backend == "console":
            logger.warning("EMAIL to=%s subject=%s body=%s", recipient, subject, body)
            return

        if not settings.smtp_host:
            raise AppError(503, "Email service is not configured")

        message = EmailMessage()
        message["From"] = str(settings.email_from)
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)

        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
                if settings.smtp_use_tls:
                    smtp.starttls()
                if settings.smtp_username and settings.smtp_password:
                    smtp.login(settings.smtp_username, settings.smtp_password)
                smtp.send_message(message)
        except OSError as exc:
            logger.exception("Email delivery failed")
            raise AppError(503, "Email could not be delivered") from exc

    def send_otp(self, recipient: str, code: str) -> None:
        self.send(
            recipient,
            "Verify your Expense Tracker account",
            f"Your verification code is {code}. "
            f"It expires in {settings.otp_expire_minutes} minutes.",
        )

    def send_notification(self, recipient: str, subject: str, message: str) -> None:
        self.send(recipient, subject, message)


@lru_cache
def get_email_service() -> EmailService:
    return EmailService()
