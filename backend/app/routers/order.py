
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.order import Order

from app.schemas.order import (
    OrderPreviewResponse,
    PlaceOrderRequest,
    OrderResponse
)

from app.services.order_service import (
    preview_order,
    place_order,
    track_order,
    cancel_order,
    advance_order_status
)

router = APIRouter(
    prefix="/orders",
    tags=["Orders"]
)


@router.post("/preview", response_model=OrderPreviewResponse)
def create_order_preview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return preview_order(db, current_user)


@router.post("/place", response_model=OrderResponse)
def create_order(
    order_data: PlaceOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return place_order(
        db=db,
        user=current_user,
        confirmation_id=order_data.confirmation_id
    )


# Get all orders belonging to the authenticated user
@router.get("/", response_model=list[OrderResponse])
def get_my_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return (
        db.query(Order)
        .filter(Order.user_id == current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )


@router.get("/{order_id}", response_model=OrderResponse)
def get_order_tracking(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return track_order(
        db=db,
        user=current_user,
        order_id=order_id
    )


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_customer_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return cancel_order(
        db=db,
        user=current_user,
        order_id=order_id
    )


@router.post("/{order_id}/advance", response_model=OrderResponse)
def advance_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return advance_order_status(
        db=db,
        user=current_user,
        order_id=order_id
    )
