
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database.session import engine
from app.models.user import User
from app.models.user_token import UserToken
from app.core.security import hash_token


# Extract Bearer token from Authorization header
bearer_scheme = HTTPBearer()


# Database dependency
def get_db():
    with Session(engine) as session:
        yield session


# Authentication dependency
def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials,
        Depends(bearer_scheme)
    ],
    db: Session = Depends(get_db)
) -> User:

    # 1. Get original token
    raw_token = credentials.credentials

    # 2. Hash the token
    hashed_token = hash_token(raw_token)

    # 3. Find token record
    token_record = (
        db.query(UserToken)
        .filter(UserToken.token_hash == hashed_token)
        .first()
    )

    # 4. Validate token
    if not token_record:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token"
        )

    # 5. Check expiration
    if token_record.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=401,
            detail="Authentication token expired"
        )

    # 6. Check revocation
    if token_record.revoked_at is not None:
        raise HTTPException(
            status_code=401,
            detail="Authentication token revoked"
        )

    # 7. Retrieve user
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
