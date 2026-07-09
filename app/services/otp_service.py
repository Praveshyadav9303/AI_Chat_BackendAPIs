import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.otp import OTPPurpose, OTPToken
from app.models.user import User


class OTPService:
    def generate_code(self) -> str:
        lower = 10 ** (settings.otp_length - 1)
        upper = (10**settings.otp_length) - 1
        return str(secrets.randbelow(upper - lower + 1) + lower)

    def create_otp(self, db: Session, user: User, purpose: OTPPurpose, expire_minutes: int) -> OTPToken:
        db.execute(
            update(OTPToken)
            .where(
                OTPToken.user_id == user.id,
                OTPToken.purpose == purpose,
                OTPToken.is_used.is_(False),
            )
            .values(is_used=True)
        )
        otp = OTPToken(
            user_id=user.id,
            otp_code=self.generate_code(),
            purpose=purpose,
            expires_at=datetime.now(UTC) + timedelta(minutes=expire_minutes),
        )
        db.add(otp)
        db.flush()
        return otp

    def verify_otp(self, db: Session, user: User, otp_code: str, purpose: OTPPurpose) -> OTPToken | None:
        stmt = (
            select(OTPToken)
            .where(
                OTPToken.user_id == user.id,
                OTPToken.otp_code == otp_code,
                OTPToken.purpose == purpose,
                OTPToken.is_used.is_(False),
                OTPToken.expires_at > datetime.now(UTC),
            )
            .order_by(OTPToken.created_at.desc())
        )
        return db.scalar(stmt)

    def mark_used(self, otp: OTPToken) -> None:
        otp.is_used = True
