
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user , get_db
from app.models.user import User
from app.models.user_profile import UserProfile
from app.schemas.user import UserProfileUpdate , UserProfileResponse


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


@router.get("/me", response_model=UserProfileResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    if not current_user.profile:
        raise HTTPException(
            status_code=404,
            detail="User profile not found"
        )

    return current_user.profile


@router.patch("/me/address", response_model=UserProfileResponse)
def update_delivery_address(
    profile_data: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    profile = current_user.profile

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="User profile not found"
        )

    profile.address = profile_data.address

    try:
        db.commit()
        db.refresh(profile)
    except Exception:
        db.rollback()
        raise

    return profile
