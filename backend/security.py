"""Password hashing and short-lived signed access tokens."""
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from .config import get_settings

_password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _password_hash.verify(password, hashed)
    except Exception:
        return False


def create_access_token(user_id: int) -> tuple[str, int]:
    settings = get_settings()
    lifetime = settings.access_token_minutes * 60
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(seconds=lifetime)},
        settings.noir_secret_key,
        algorithm=ALGORITHM,
    )
    return token, lifetime


def decode_access_token(token: str) -> int:
    settings = get_settings()
    payload = jwt.decode(token, settings.noir_secret_key, algorithms=[ALGORITHM])
    subject = payload.get("sub")
    if not subject or not str(subject).isdigit():
        raise jwt.InvalidTokenError("Invalid subject")
    return int(subject)
