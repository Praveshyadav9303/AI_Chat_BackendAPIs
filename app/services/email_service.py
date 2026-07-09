import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    def send_otp(self, to_email: str, otp_code: str, purpose: str) -> None:
        if settings.app_env == "development" or not settings.email_username:
            logger.info("Email OTP for %s (%s): %s", to_email, purpose, otp_code)
            return

        message = EmailMessage()
        message["Subject"] = f"{settings.app_name} OTP"
        message["From"] = settings.email_from or settings.email_username
        message["To"] = to_email
        message.set_content(f"Your {purpose.replace('_', ' ')} OTP is {otp_code}.")

        with smtplib.SMTP(settings.email_host, settings.email_port) as server:
            server.starttls()
            server.login(settings.email_username, settings.email_password or "")
            server.send_message(message)
