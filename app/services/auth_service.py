from uuid import UUID

from fastapi import status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.otp import OTPPurpose
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RefreshTokenResponse,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    VerifyRequest,
)
from app.services.email_service import EmailService
from app.services.otp_service import OTPService
from app.services.sms_service import SMSService
from app.utils.exceptions import AppError


class AuthService:
    def __init__(self) -> None:
        self.otp_service = OTPService()
        self.email_service = EmailService()
        self.sms_service = SMSService()

    def register(self, db: Session, payload: RegisterRequest) -> User:
        if payload.email and self.get_user_by_email(db, str(payload.email)):
            raise AppError("Email already registered", status.HTTP_409_CONFLICT)
        if payload.phone and self.get_user_by_phone(db, payload.phone):
            raise AppError("Phone already registered", status.HTTP_409_CONFLICT)

        user = User(
            email=str(payload.email) if payload.email else None,
            phone=payload.phone,
            hashed_password=hash_password(payload.password),
        )
        db.add(user)
        db.flush()

        otp = self.otp_service.create_otp(
            db=db,
            user=user,
            purpose=OTPPurpose.verification,
            expire_minutes=settings.otp_expire_minutes,
        )
        db.commit()
        db.refresh(user)
        self.deliver_otp(user, otp.otp_code, OTPPurpose.verification.value)
        return user

    def verify_user(self, db: Session, payload: VerifyRequest) -> None:
        user = self.get_user_by_contact(db, email=str(payload.email) if payload.email else None, phone=payload.phone)
        if not user:
            raise AppError("User not found", status.HTTP_404_NOT_FOUND)
        if user.is_verified:
            raise AppError("User is already verified")

        otp = self.otp_service.verify_otp(db, user, payload.otp, OTPPurpose.verification)
        if not otp:
            raise AppError("Invalid or expired OTP", status.HTTP_400_BAD_REQUEST)

        self.otp_service.mark_used(otp)
        user.is_verified = True
        db.commit()

    def login(self, db: Session, payload: LoginRequest) -> TokenResponse:
        user = self.get_user_by_identifier(db, payload.identifier)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise AppError("Invalid credentials", status.HTTP_401_UNAUTHORIZED)
        if not user.is_active:
            raise AppError("User account is inactive", status.HTTP_403_FORBIDDEN)
        if not user.is_verified:
            raise AppError("User is not verified", status.HTTP_403_FORBIDDEN)

        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
        )

    def forgot_password(self, db: Session, payload: ForgotPasswordRequest) -> None:
        user = self.get_user_by_identifier(db, payload.identifier)
        if not user:
            return

        otp = self.otp_service.create_otp(
            db=db,
            user=user,
            purpose=OTPPurpose.password_reset,
            expire_minutes=settings.password_reset_token_expire_minutes,
        )
        db.commit()
        self.deliver_otp(user, otp.otp_code, OTPPurpose.password_reset.value)

    def reset_password(self, db: Session, payload: ResetPasswordRequest) -> None:
        user = self.get_user_by_identifier(db, payload.identifier)
        if not user:
            raise AppError("Invalid or expired reset OTP", status.HTTP_400_BAD_REQUEST)

        otp = self.otp_service.verify_otp(db, user, payload.otp, OTPPurpose.password_reset)
        if not otp:
            raise AppError("Invalid or expired reset OTP", status.HTTP_400_BAD_REQUEST)

        self.otp_service.mark_used(otp)
        user.hashed_password = hash_password(payload.new_password)
        db.commit()

    def refresh_access_token(self, db: Session, refresh_token: str) -> RefreshTokenResponse:
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
            user_id = UUID(payload["sub"])
        except (ValueError, KeyError):
            raise AppError("Invalid refresh token", status.HTTP_401_UNAUTHORIZED) from None

        user = db.get(User, user_id)
        if not user or not user.is_active:
            raise AppError("Invalid refresh token", status.HTTP_401_UNAUTHORIZED)

        return RefreshTokenResponse(access_token=create_access_token(user.id))

    def get_current_user_from_token(self, db: Session, token: str) -> User:
        try:
            payload = decode_token(token, expected_type="access")
            user_id = UUID(payload["sub"])
        except (ValueError, KeyError):
            raise AppError("Invalid authentication credentials", status.HTTP_401_UNAUTHORIZED) from None

        user = db.get(User, user_id)
        if not user or not user.is_active:
            raise AppError("User not found or inactive", status.HTTP_401_UNAUTHORIZED)
        return user

    def deliver_otp(self, user: User, otp_code: str, purpose: str) -> None:
        if user.email:
            self.email_service.send_otp(user.email, otp_code, purpose)
        if user.phone:
            self.sms_service.send_otp(user.phone, otp_code, purpose)

    def get_user_by_email(self, db: Session, email: str) -> User | None:
        return db.scalar(select(User).where(User.email == email))

    def get_user_by_phone(self, db: Session, phone: str) -> User | None:
        return db.scalar(select(User).where(User.phone == phone))

    def get_user_by_identifier(self, db: Session, identifier: str) -> User | None:
        return db.scalar(select(User).where(or_(User.email == identifier, User.phone == identifier)))

    def get_user_by_contact(self, db: Session, email: str | None, phone: str | None) -> User | None:
        filters = []
        if email:
            filters.append(User.email == email)
        if phone:
            filters.append(User.phone == phone)
        return db.scalar(select(User).where(or_(*filters))) if filters else None
