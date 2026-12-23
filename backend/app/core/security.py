
import secrets
import hashlib


def generate_access_token() -> str:
    """Generate a secure random access token."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Convert the token into a SHA-256 hash."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
