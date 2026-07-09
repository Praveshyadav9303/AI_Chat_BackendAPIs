from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
    RegisterResponse,
    ResetPasswordRequest,
    TokenResponse,
    VerifyRequest,
)
from app.schemas.user import UserRead
from app.services.auth_service import AuthService

router = APIRouter()
bearer_scheme = HTTPBearer(auto_error=True)
auth_service = AuthService()


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    return auth_service.get_current_user_from_token(db, credentials.credentials)


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Annotated[Session, Depends(get_db)]) -> RegisterResponse:
    user = auth_service.register(db, payload)
    return RegisterResponse(message="Registration successful. Verify your account with the OTP.", user=user)


@router.post("/verify", response_model=MessageResponse)
def verify(payload: VerifyRequest, db: Annotated[Session, Depends(get_db)]) -> MessageResponse:
    auth_service.verify_user(db, payload)
    return MessageResponse(message="User verified successfully")


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    return auth_service.login(db, payload)


@router.post("/refresh", response_model=RefreshTokenResponse)
def refresh(payload: RefreshTokenRequest, db: Annotated[Session, Depends(get_db)]) -> RefreshTokenResponse:
    return auth_service.refresh_access_token(db, payload.refresh_token)


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest, db: Annotated[Session, Depends(get_db)]
) -> MessageResponse:
    auth_service.forgot_password(db, payload)
    return MessageResponse(message="If the account exists, a reset OTP has been sent")


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest, db: Annotated[Session, Depends(get_db)]
) -> MessageResponse:
    auth_service.reset_password(db, payload)
    return MessageResponse(message="Password reset successfully")


@router.get("/me", response_model=UserRead)
def me(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    return current_user
