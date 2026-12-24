
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_token import UserToken
from app.core.security import hash_token


def get_authenticated_user(
    db: Session,
    authorization: str | None
) -> User:

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authorization header missing"
        )

    scheme, _, raw_token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not raw_token.strip():
        raise HTTPException(
            status_code=401,
            detail="Invalid authorization header"
        )

    hashed_token = hash_token(raw_token.strip())

    token_record = (
        db.query(UserToken)
        .filter(UserToken.token_hash == hashed_token)
        .first()
    )

    if not token_record:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token"
        )

    if token_record.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=401,
            detail="Authentication token expired"
        )

    if token_record.revoked_at is not None:
        raise HTTPException(
            status_code=401,
            detail="Authentication token revoked"
        )

    user = (
        db.query(User)
        .filter(User.id == token_record.user_id)
        .first()
    )

    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="User is inactive or does not exist"
        )

    return user
