
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.user_token import UserToken

from app.core.security import (
    generate_access_token,
    hash_token,
    hash_password,
    verify_password
)


TOKEN_EXPIRY_HOURS = 24


def create_access_token_for_user(db: Session, user: User) -> str:
    """Generate and store a hashed access token."""

    raw_token = generate_access_token()

    token_record = UserToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=datetime.now(timezone.utc)
        + timedelta(hours=TOKEN_EXPIRY_HOURS)
    )

    db.add(token_record)
    return raw_token


def register_user(db: Session, profile_data):
    """Register a customer and create their profile."""

    email = profile_data.email.lower()

    existing_user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if existing_user:
        raise ValueError("Email is already registered")

    user = User(
        email=email,
        password_hash=hash_password(profile_data.password)
    )

    try:
        db.add(user)
        db.flush()

        profile = UserProfile(
            user_id=user.id,
            diet=profile_data.diet,
            allergens=profile_data.allergens,
            city=profile_data.city,
            address=f"{profile_data.city}, India",
            default_budget=profile_data.budget
        )

        db.add(profile)

        raw_token = create_access_token_for_user(db, user)

        db.commit()
        db.refresh(user)

        return user, raw_token

    except Exception:
        db.rollback()
        raise


def authenticate_user(db: Session, email: str, password: str):
    """Verify customer credentials and issue an access token."""

    user = (
        db.query(User)
        .filter(User.email == email.lower())
        .first()
    )

    if not user or not user.password_hash:
        return None

    if not verify_password(password, user.password_hash):
        return None

    if not user.is_active:
        return None

    try:
        raw_token = create_access_token_for_user(db, user)
        db.commit()

        return user, raw_token

    except Exception:
        db.rollback()
        raise


def revoke_access_token(db: Session, raw_token: str) -> bool:
    """Revoke an existing access token."""

    token_record = (
        db.query(UserToken)
        .filter(UserToken.token_hash == hash_token(raw_token))
        .first()
    )

    if not token_record or token_record.revoked_at is not None:
        return False

    token_record.revoked_at = datetime.now(timezone.utc)

    db.commit()
    return True


def create_eval_user(db: Session, profile_data):
    """Create a fresh evaluation user and issue an access token."""

    user = User()
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        diet=profile_data.diet,
        allergens=profile_data.allergens,
        city=profile_data.city,
        address=f"{profile_data.city}, India",
        default_budget=profile_data.budget
    )

    raw_token = create_access_token_for_user(db, user)

    try:
        db.add(profile)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return raw_token
