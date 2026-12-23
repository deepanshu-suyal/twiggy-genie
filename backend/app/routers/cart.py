
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.models.user import User

from app.schemas.cart import (
    CartItemCreate,
    CartItemUpdate,
    CartResponse
)

from app.services.cart_service import (
    view_cart,
    add_item_to_cart,
    change_item_quantity,
    delete_item_from_cart
)


router = APIRouter(
    prefix="/cart",
    tags=["Cart"]
)


# View current user's cart
@router.get("/", response_model=CartResponse)
def get_my_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return view_cart(db, current_user)


# Add a dish to cart
@router.post("/items", response_model=CartResponse)
def add_cart_item(
    item_data: CartItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return add_item_to_cart(
        db=db,
        user=current_user,
        dish_id=item_data.dish_id,
        quantity=item_data.quantity
    )


# Update dish quantity
@router.patch("/items/{dish_id}", response_model=CartResponse)
def update_cart_item(
    dish_id: str,
    item_data: CartItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return change_item_quantity(
        db=db,
        user=current_user,
        dish_id=dish_id,
        quantity=item_data.quantity
    )


# Remove a dish from cart
@router.delete("/items/{dish_id}", response_model=CartResponse)
def remove_cart_item(
    dish_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return delete_item_from_cart(
        db=db,
        user=current_user,
        dish_id=dish_id
    )
