
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.cart import Cart
from app.models.restaurant import Restaurant
from app.models.order_confirmation import OrderConfirmation
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.user import User

from app.core.order_security import (
    generate_confirmation_id,
    hash_confirmation_id,
    generate_cart_fingerprint,
)

from app.services.cart_service import validate_dish_for_user


# =========================================
# CONFIRMATION VALIDATION
# =========================================

def get_confirmation_for_approval(
    db: Session,
    user: User,
    confirmation_id: str
):
    confirmation = (
        db.query(OrderConfirmation)
        .filter(
            OrderConfirmation.confirmation_hash
            == hash_confirmation_id(confirmation_id),
            OrderConfirmation.user_id == user.id
        )
        .with_for_update()
        .first()
    )

    if not confirmation:
        raise HTTPException(
            status_code=400,
            detail="Invalid confirmation ID"
        )

    now = datetime.now(timezone.utc)

    if confirmation.expires_at <= now:
        raise HTTPException(
            status_code=400,
            detail="Confirmation ID has expired"
        )

    if confirmation.used_at is not None:
        raise HTTPException(
            status_code=400,
            detail="Confirmation ID has already been used"
        )

    return confirmation


# =========================================
# FIRST USER APPROVAL
# =========================================


def record_user_approval(
    db: Session,
    user: User,
    confirmation_id: str
):
    try:
        confirmation = get_confirmation_for_approval(
            db=db,
            user=user,
            confirmation_id=confirmation_id
        )

        if confirmation.user_approved:
            raise HTTPException(
                status_code=409,
                detail="First approval has already been recorded."
            )

        confirmation.user_approved = True
        confirmation.approved_at = datetime.now(timezone.utc)

        db.commit()

        return {
            "success": True,
            "message": "First approval recorded.",
            "additional_confirmation_required":
                confirmation.total_amount > Decimal("2000.00")
        }

    except Exception:
        db.rollback()
        raise


# =========================================
# SECOND APPROVAL FOR HIGH-VALUE ORDERS
# =========================================


def record_high_value_approval(
    db: Session,
    user: User,
    confirmation_id: str,
    approved_amount: Decimal
):
    try:
        confirmation = get_confirmation_for_approval(
            db=db,
            user=user,
            confirmation_id=confirmation_id
        )

        if not confirmation.user_approved:
            raise HTTPException(
                status_code=400,
                detail="First approval is required."
            )

        if confirmation.high_value_approved:
            raise HTTPException(
                status_code=409,
                detail="High-value approval has already been recorded."
            )

        if confirmation.total_amount <= Decimal("2000.00"):
            raise HTTPException(
                status_code=400,
                detail="Second approval is not required for this order."
            )

        if Decimal(str(approved_amount)) != confirmation.total_amount:
            raise HTTPException(
                status_code=400,
                detail="Approved amount does not match the order total."
            )

        confirmation.high_value_approved = True
        confirmation.high_value_approved_at = datetime.now(timezone.utc)

        db.commit()

        return {
            "success": True,
            "message": "High-value approval recorded."
        }

    except Exception:
        db.rollback()
        raise



# =========================================
# SHARED CART VALIDATION
# =========================================

def validate_cart_for_checkout(cart, user):
    """
    Revalidate every dish against the user's current
    dietary preference and allergen restrictions.
    """

    if not cart or not cart.items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    for item in cart.items:
        if not item.dish:
            raise HTTPException(
                status_code=400,
                detail="A dish in your cart is unavailable."
            )

        validate_dish_for_user(
            dish=item.dish,
            user=user
        )


# =========================================
# PREVIEW ORDER
# =========================================

def preview_order(db: Session, user: User):

    # 1. Get active cart
    cart = (
        db.query(Cart)
        .filter(
            Cart.user_id == user.id,
            Cart.status == "active"
        )
        .first()
    )

    if not cart or not cart.items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    # 2. Validate current dietary preferences and allergens
    validate_cart_for_checkout(cart, user)

    # 3. Validate delivery address
    profile = user.profile

    if not profile or not profile.address:
        raise HTTPException(
            status_code=400,
            detail="Please update your delivery address first"
        )

    # 4. Identify restaurant
    first_dish = cart.items[0].dish
    restaurant_id = first_dish.restaurant_id

    # 5. Prevent multiple restaurant orders
    for item in cart.items:
        if item.dish.restaurant_id != restaurant_id:
            raise HTTPException(
                status_code=400,
                detail="All cart items must belong to one restaurant"
            )

    # 6. Validate restaurant availability
    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == restaurant_id)
        .first()
    )

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    if not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )

    # 7. Calculate price from database
    preview_items = []
    total_amount = Decimal("0.00")

    for item in cart.items:
        dish = item.dish

        unit_price = Decimal(str(dish.price))
        subtotal = unit_price * item.quantity

        total_amount += subtotal

        preview_items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": unit_price,
            "subtotal": subtotal
        })

    # 8. Generate confirmation ID
    confirmation_id = generate_confirmation_id()

    # 9. Generate cart fingerprint
    cart_fingerprint = generate_cart_fingerprint(cart.items)

    expires_at = (
        datetime.now(timezone.utc) + timedelta(minutes=5)
    )

    confirmation = OrderConfirmation(
        user_id=user.id,
        cart_id=cart.id,
        confirmation_hash=hash_confirmation_id(confirmation_id),
        cart_fingerprint=cart_fingerprint,
        restaurant_id=restaurant.id,
        total_amount=total_amount,
        delivery_address=profile.address,
        expires_at=expires_at
    )

    try:
        db.add(confirmation)
        db.commit()
    except Exception:
        db.rollback()
        raise

    # 10. Return preview
    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "items": preview_items,
        "total_amount": total_amount,
        "delivery_address": profile.address,
        "confirmation_id": confirmation_id,
        "expires_at": expires_at
    }


# =========================================
# PLACE ORDER
# =========================================

def place_order(
    db: Session,
    user: User,
    confirmation_id: str
):

    # 1. Validate and lock confirmation
    confirmation = get_confirmation_for_approval(
        db=db,
        user=user,
        confirmation_id=confirmation_id
    )

    # 2. Get and lock active cart
    cart = (
        db.query(Cart)
        .filter(
            Cart.id == confirmation.cart_id,
            Cart.user_id == user.id,
            Cart.status == "active"
        )
        .with_for_update()
        .first()
    )

    if not cart or not cart.items:
        raise HTTPException(
            status_code=400,
            detail="Cart is unavailable or empty"
        )

    # 3. Revalidate dietary and allergen restrictions
    # This catches preference changes after preview.
    validate_cart_for_checkout(cart, user)

    # 4. Verify cart fingerprint
    current_fingerprint = generate_cart_fingerprint(cart.items)

    if current_fingerprint != confirmation.cart_fingerprint:
        raise HTTPException(
            status_code=400,
            detail="Cart has changed. Please preview your order again"
        )

    # 5. Validate restaurant
    restaurant = (
        db.query(Restaurant)
        .filter(
            Restaurant.id == confirmation.restaurant_id
        )
        .first()
    )

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )

    # 6. Recalculate current price from database
    current_total = Decimal("0.00")

    for item in cart.items:
        current_total += (
            Decimal(str(item.dish.price)) * item.quantity
        )

    if current_total != confirmation.total_amount:
        raise HTTPException(
            status_code=400,
            detail="Dish prices changed. Please preview your order again"
        )

    # 7. Verify first approval
    if not confirmation.user_approved:
        raise HTTPException(
            status_code=403,
            detail="User approval is required before placing this order."
        )

    # 8. Verify second approval above ₹2000
    if (
        confirmation.total_amount > Decimal("2000.00")
        and not confirmation.high_value_approved
    ):
        raise HTTPException(
            status_code=403,
            detail="Additional approval is required for this high-value order."
        )

    # 9. Create order
    order = Order(
        user_id=user.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        total_amount=confirmation.total_amount,
        delivery_address=confirmation.delivery_address
    )

    db.add(order)
    db.flush()

    # 10. Save order item snapshots
    for item in cart.items:
        order_item = OrderItem(
            order_id=order.id,
            dish_id=item.dish_id,
            dish_name=item.dish.name,
            quantity=item.quantity,
            unit_price=Decimal(str(item.dish.price))
        )

        db.add(order_item)

    # 11. Consume confirmation and close cart
    confirmation.used_at = datetime.now(timezone.utc)
    cart.status = "checked_out"

    # 12. Commit transaction
    try:
        db.commit()
        db.refresh(order)

    except Exception:
        db.rollback()
        raise

    return order


# =========================================
# TRACK ORDER
# =========================================

def track_order(
    db: Session,
    user: User,
    order_id: UUID
):

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id
        )
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order


# =========================================
# CANCEL ORDER
# =========================================

def cancel_order(
    db: Session,
    user: User,
    order_id: UUID
):

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id
        )
        .with_for_update()
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if order.status == "CANCELLED":
        raise HTTPException(
            status_code=400,
            detail="Order is already cancelled"
        )

    if order.status not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(
            status_code=400,
            detail=f"Order cannot be cancelled when status is {order.status}"
        )

    order.status = "CANCELLED"

    db.commit()
    db.refresh(order)

    return order


# =========================================
# ADVANCE ORDER STATUS
# =========================================

def advance_order_status(
    db: Session,
    user: User,
    order_id: UUID
):

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id
        )
        .with_for_update()
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    transitions = {
        "PLACED": "ACCEPTED",
        "ACCEPTED": "PREPARING",
        "PREPARING": "OUT_FOR_DELIVERY",
        "OUT_FOR_DELIVERY": "DELIVERED"
    }

    next_status = transitions.get(order.status)

    if not next_status:
        raise HTTPException(
            status_code=400,
            detail=f"Order cannot advance from status {order.status}"
        )

    order.status = next_status

    db.commit()
    db.refresh(order)

    return order
