
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.user_token import UserToken

from app.core.security import generate_access_token, hash_token


def create_eval_user(db: Session, profile_data):
    # Create a fresh user
    user = User()
    db.add(user)
    db.flush()

    # Create the user's profile
    profile = UserProfile(
        user_id=user.id,
        diet=profile_data.diet,
        allergens=profile_data.allergens,
        city=profile_data.city,
        default_budget=profile_data.budget
    )

    # Generate a secure token
    raw_token = generate_access_token()

    token_record = UserToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24)
    )

    try:
        db.add_all([profile, token_record])
        db.commit()
    except Exception:
        db.rollback()
        raise

    return raw_token
