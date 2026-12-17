import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

SESSION_COOKIE = "taskboard_session"
CSRF_HEADER = "X-CSRF-Token"

password_hasher = PasswordHasher(time_cost=4)


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except VerificationError:
        return False


def needs_rehash(password_hash: str) -> bool:
    return password_hasher.check_needs_rehash(password_hash)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def verify_csrf_token(expected: str, provided: str | None) -> bool:
    return provided is not None and secrets.compare_digest(expected, provided)
