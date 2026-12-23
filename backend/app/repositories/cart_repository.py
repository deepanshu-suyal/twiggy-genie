
from uuid import UUID

from sqlalchemy.orm import Session, selectinload

from app.models.cart import Cart, CartItem


def get_active_cart(db: Session, user_id: UUID):
    return (
        db.query(Cart)
        .options(selectinload(Cart.items))
        .filter(
            Cart.user_id == user_id,
            Cart.status == "active"
        )
        .first()
    )


def create_cart(db: Session, user_id: UUID):
    cart = Cart(user_id=user_id, status="active")

    db.add(cart)
    db.flush()

    return cart


def get_cart_item(
    db: Session,
    cart_id: UUID,
    dish_id: str
):
    return (
        db.query(CartItem)
        .filter(
            CartItem.cart_id == cart_id,
            CartItem.dish_id == dish_id
        )
        .first()
    )


def add_cart_item(
    db: Session,
    cart_id: UUID,
    dish_id: str,
    quantity: int
):
    item = get_cart_item(db, cart_id, dish_id)

    if item:
        item.quantity += quantity
    else:
        item = CartItem(
            cart_id=cart_id,
            dish_id=dish_id,
            quantity=quantity
        )
        db.add(item)

    db.flush()
    return item


def update_cart_item(
    db: Session,
    item: CartItem,
    quantity: int
):
    item.quantity = quantity
    db.flush()
    return item


def remove_cart_item(db: Session, item: CartItem):
    db.delete(item)
    db.flush()
