"""Authentication request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator

from app.core.security import normalize_email, validate_password


class RegisterRequest(BaseModel):
    """Payload for `POST /api/auth/register`."""

    email: EmailStr
    password: SecretStr
    invite_code: str | None = Field(default=None, max_length=200)

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value: object) -> object:
        if isinstance(value, str):
            return normalize_email(value)
        return value

    @field_validator("password")
    @classmethod
    def check_password(cls, value: SecretStr) -> SecretStr:
        validate_password(value.get_secret_value())
        return value


class LoginRequest(BaseModel):
    """Payload for `POST /api/auth/login`."""

    # Plain text, not EmailStr: the local bootstrap account uses a reserved
    # `.local` domain, and login must be able to reach any stored account.
    email: str = Field(min_length=3, max_length=320)
    password: SecretStr = Field(max_length=256)

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value: object) -> object:
        if isinstance(value, str):
            return normalize_email(value)
        return value


class AccountRead(BaseModel):
    """The current account, without any credentials."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    created_at: datetime


class DeleteAccountRequest(BaseModel):
    """Payload for `DELETE /api/auth/account`.

    Repeating the email and password keeps a destructive action deliberate and
    protects against a stray request with a stolen session cookie.
    """

    email: str = Field(min_length=3, max_length=320)
    password: SecretStr = Field(max_length=256)

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value: object) -> object:
        if isinstance(value, str):
            return normalize_email(value)
        return value
