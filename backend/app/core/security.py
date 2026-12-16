"""Password hashing and session token helpers."""

import hashlib
import hmac

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

PASSWORD_MIN_LENGTH = 12
PASSWORD_MAX_LENGTH = 128

# argon2-cffi uses Argon2id by default.
_PASSWORD_HASHER = PasswordHasher()

# Verifying against this hash when an account is unknown or passwordless keeps
# the response time similar and avoids revealing which emails exist.
_DUMMY_HASH = _PASSWORD_HASHER.hash("atlas-timing-equalizer")


def normalize_email(value: str) -> str:
    """Trim and lowercase an email so lookups are case-insensitive."""

    return value.strip().lower()


def validate_password(password: str) -> str:
    """Enforce the account password policy and return the password."""

    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValueError(
            f"Password must be at least {PASSWORD_MIN_LENGTH} characters."
        )
    if len(password) > PASSWORD_MAX_LENGTH:
        raise ValueError(
            f"Password must be at most {PASSWORD_MAX_LENGTH} characters."
        )
    if not password.strip():
        raise ValueError("Password cannot be blank.")
    return password


def hash_password(password: str) -> str:
    """Hash a password with Argon2id."""

    return _PASSWORD_HASHER.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    """Check a password against a stored hash without raising."""

    if password_hash is None:
        try:
            _PASSWORD_HASHER.verify(_DUMMY_HASH, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            pass
        return False

    try:
        return _PASSWORD_HASHER.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def hash_session_token(token: str, secret: str) -> str:
    """Key a session token with the server secret before storing it."""

    return hmac.new(
        secret.encode("utf-8"), token.encode("utf-8"), hashlib.sha256
    ).hexdigest()
