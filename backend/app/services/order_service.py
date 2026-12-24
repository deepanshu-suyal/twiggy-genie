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
    generate_cart_fingerprint
)



def get_confirmation_for_approval(db: Session, user, confirmation_id: str):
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


def record_user_approval(db: Session, user, confirmation_id: str):
    try:
        confirmation = get_confirmation_for_approval(
            db, user, confirmation_id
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


def record_high_value_approval(
    db: Session,
    user,
    confirmation_id: str,
    approved_amount: Decimal
):
    try:
        confirmation = get_confirmation_for_approval(
            db, user, confirmation_id
        )

        if not confirmation.user_approved:
            raise HTTPException(
                status_code=400,
                detail="First approval is required."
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


def preview_order(db: Session, user):
    # 1. Get the user's active cart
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

    # 2. Check delivery address
    profile = user.profile

    if not profile or not profile.address:
        raise HTTPException(
            status_code=400,
            detail="Please update your delivery address first"
        )

    # 3. Get restaurant from the first dish
    first_dish = cart.items[0].dish
    restaurant_id = first_dish.restaurant_id

    # 4. Ensure all dishes belong to the same restaurant
    for item in cart.items:
        if item.dish.restaurant_id != restaurant_id:
            raise HTTPException(
                status_code=400,
                detail="All cart items must belong to one restaurant"
            )

    # 5. Check restaurant availability
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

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

    # 6. Calculate total using database prices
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

    # 7. Generate confirmation ID
    confirmation_id = generate_confirmation_id()

    # 8. Generate cart fingerprint
    cart_fingerprint = generate_cart_fingerprint(cart.items)

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)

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

    # 9. Return preview
    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "items": preview_items,
        "total_amount": total_amount,
        "delivery_address": profile.address,
        "confirmation_id": confirmation_id,
        "expires_at": expires_at
    }


def place_order(db: Session, user, confirmation_id: str):

    # 1. Find and lock the confirmation record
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

    # 2. Check confirmation expiry
    now = datetime.now(timezone.utc)

    if confirmation.expires_at <= now:
        raise HTTPException(
            status_code=400,
            detail="Confirmation ID has expired"
        )

    # 3. Prevent confirmation ID reuse
    if confirmation.used_at is not None:
        raise HTTPException(
            status_code=400,
            detail="Confirmation ID has already been used"
        )

    # 4. Get and lock the user's active cart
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

    # 5. Generate current cart fingerprint
    current_fingerprint = generate_cart_fingerprint(cart.items)

    # DEBUG OUTPUT
    print("\n========== CART FINGERPRINT DEBUG ==========")
    print("Preview fingerprint:", confirmation.cart_fingerprint)
    print("Current fingerprint:", current_fingerprint)
    print(
        "Fingerprint match:",
        current_fingerprint == confirmation.cart_fingerprint
    )
    print("============================================\n")
    # 6. Validate cart has not changed since preview
    if current_fingerprint != confirmation.cart_fingerprint:
        raise HTTPException(
            status_code=400,
            detail="Cart has changed. Please preview your order again"
        )


    # 6. Check restaurant availability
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

    # 7. Recalculate current cart total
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

    
    # 8. Enforce database-recorded user approval
    if not confirmation.user_approved:
        raise HTTPException(
            status_code=403,
            detail="User approval is required before placing this order."
        )

    # 9. Enforce second approval for orders above ₹2,000
    if (
        confirmation.total_amount > Decimal("2000.00")
        and not confirmation.high_value_approved
    ):
        raise HTTPException(
            status_code=403,
            detail="Additional approval is required for this high-value order."
        )


    # 10. Create order
    order = Order(
        user_id=user.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        total_amount=confirmation.total_amount,
        delivery_address=confirmation.delivery_address
    )

    db.add(order)
    db.flush()

    # 11. Save order item snapshots
    for item in cart.items:
        order_item = OrderItem(
            order_id=order.id,
            dish_id=item.dish_id,
            dish_name=item.dish.name,
            quantity=item.quantity,
            unit_price=Decimal(str(item.dish.price))
        )

        db.add(order_item)

    # 12. Consume confirmation and close cart
    confirmation.used_at = now
    cart.status = "checked_out"

    # 13. Commit transaction
    try:
        db.commit()
        db.refresh(order)

    except Exception:
        db.rollback()
        raise

    return order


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

