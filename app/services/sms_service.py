import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class SMSService:
    def send_otp(self, to_phone: str, otp_code: str, purpose: str) -> None:
        if settings.app_env == "development" or settings.sms_provider != "twilio":
            logger.info("SMS OTP for %s (%s): %s", to_phone, purpose, otp_code)
            return

        from twilio.rest import Client

        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        client.messages.create(
            body=f"Your {settings.app_name} {purpose.replace('_', ' ')} OTP is {otp_code}.",
            from_=settings.twilio_phone_number,
            to=to_phone,
        )
