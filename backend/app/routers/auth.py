
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_current_user,
    get_db,
    bearer_scheme
)
from app.models.user import User
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    AuthTokenResponse,
    MessageResponse
)
from app.schemas.user import (
    UserProfileUpdate,
    UserProfileResponse,
    UserPreferencesUpdate
)
from app.services.auth_service import (
    register_user,
    authenticate_user,
    revoke_access_token
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

def build_profile_response(current_user: User):
    profile = current_user.profile

    return {
        "user_id": profile.user_id,
        "email": current_user.email,
        "address": profile.address,
        "city": profile.city,
        "diet": profile.diet,
        "allergens": profile.allergens,
        "default_budget": profile.default_budget,
    }

@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    profile_data: RegisterRequest,
    db: Session = Depends(get_db)
):
    try:
        user, token = register_user(db, profile_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": user.id
    }


@router.post("/login", response_model=AuthTokenResponse)
def login(
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    result = authenticate_user(
        db,
        credentials.email,
        credentials.password
    )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    user, token = result

    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": user.id
    }


@router.post("/logout", response_model=MessageResponse)
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    revoked = revoke_access_token(db, credentials.credentials)

    if not revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is invalid or already revoked"
        )

    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserProfileResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    if not current_user.profile:
        raise HTTPException(
            status_code=404,
            detail="User profile not found"
        )

    profile = current_user.profile

    return {
        "user_id": profile.user_id,
        "email": current_user.email,
        "address": profile.address,
        "city": profile.city,
        "diet": profile.diet,
        "allergens": profile.allergens,
        "default_budget": profile.default_budget,
    }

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

    return build_profile_response(current_user)


@router.patch("/me/preferences", response_model=UserProfileResponse)
def update_my_preferences(
    preferences: UserPreferencesUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    profile = current_user.profile

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="User profile not found"
        )

    profile.city = preferences.city
    profile.diet = preferences.diet
    profile.allergens = preferences.allergens
    profile.default_budget = preferences.default_budget

    try:
        db.commit()
        db.refresh(profile)
    except Exception:
        db.rollback()
        raise

    return build_profile_response(current_user)
