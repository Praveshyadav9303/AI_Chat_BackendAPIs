from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.user import UserRead


class RegisterRequest(BaseModel):
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=32)
    password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def require_email_or_phone(self) -> "RegisterRequest":
        if not self.email and not self.phone:
            raise ValueError("Either email or phone is required")
        return self

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        validate_password_strength(value)
        return value


class VerifyRequest(BaseModel):
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=32)
    otp: str = Field(min_length=4, max_length=10)

    @model_validator(mode="after")
    def require_email_or_phone(self) -> "VerifyRequest":
        if not self.email and not self.phone:
            raise ValueError("Either email or phone is required")
        return self


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=320)


class ResetPasswordRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=320)
    otp: str = Field(min_length=4, max_length=10)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        validate_password_strength(value)
        return value


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class MessageResponse(BaseModel):
    message: str


class RegisterResponse(MessageResponse):
    user: UserRead


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=20)


class RefreshTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


def validate_password_strength(value: str) -> None:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password must be 72 bytes or fewer")
    if not any(char.isupper() for char in value):
        raise ValueError("Password must include at least one uppercase letter")
    if not any(char.islower() for char in value):
        raise ValueError("Password must include at least one lowercase letter")
    if not any(char.isdigit() for char in value):
        raise ValueError("Password must include at least one digit")
