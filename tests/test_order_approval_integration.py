
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi import HTTPException

from app.services.cart_service import add_item_to_cart
from app.services.order_service import (
    preview_order,
    place_order,
    record_user_approval,
    record_high_value_approval,
)


def create_order_preview(db, test_records, price):
    user = test_records["user"]
    dish = test_records["dish"]

    # Configure delivery address.
    user.profile.address = "Integration Test Address, Bengaluru"

    # Set the price for the test scenario.
    dish.price = Decimal(str(price))
    db.commit()

    # Add the dish to the user's cart.
    add_item_to_cart(
        db=db,
        user=user,
        dish_id=dish.id,
        quantity=1,
    )

    return preview_order(db=db, user=user)


def test_order_rejected_without_first_approval(db, test_records):
    user = test_records["user"]

    preview = create_order_preview(
        db, test_records, Decimal("120.00")
    )

    with pytest.raises(HTTPException) as exc:
        place_order(
            db=db,
            user=user,
            confirmation_id=preview["confirmation_id"],
        )

    assert exc.value.status_code == 403
    assert "approval is required" in exc.value.detail.lower()


def test_high_value_order_rejected_without_second_approval(
    db, test_records
):
    user = test_records["user"]

    preview = create_order_preview(
        db, test_records, Decimal("2500.00")
    )

    # Record only the first approval.
    result = record_user_approval(
        db=db,
        user=user,
        confirmation_id=preview["confirmation_id"],
    )

    assert result["success"] is True
    assert result["additional_confirmation_required"] is True

    # The second approval is missing.
    with pytest.raises(HTTPException) as exc:
        place_order(
            db=db,
            user=user,
            confirmation_id=preview["confirmation_id"],
        )

    assert exc.value.status_code == 403
    assert "additional approval" in exc.value.detail.lower()


def test_high_value_order_succeeds_after_both_approvals(
    db, test_records
):
    user = test_records["user"]

    preview = create_order_preview(
        db, test_records, Decimal("2500.00")
    )

    confirmation_id = preview["confirmation_id"]

    first = record_user_approval(
        db=db,
        user=user,
        confirmation_id=confirmation_id,
    )

    assert first["success"] is True

    second = record_high_value_approval(
        db=db,
        user=user,
        confirmation_id=confirmation_id,
        approved_amount=Decimal("2500.00"),
    )

    assert second["success"] is True

    order = place_order(
        db=db,
        user=user,
        confirmation_id=confirmation_id,
    )

    assert order is not None
    assert order.status == "PLACED"
    assert order.total_amount == Decimal("2500.00")


def test_wrong_high_value_amount_cannot_authorize_order(
    db, test_records
):
    user = test_records["user"]

    preview = create_order_preview(
        db, test_records, Decimal("2500.00")
    )

    confirmation_id = preview["confirmation_id"]

    record_user_approval(
        db=db,
        user=user,
        confirmation_id=confirmation_id,
    )

    # Attempt to approve a different amount.
    with pytest.raises(HTTPException) as exc:
        record_high_value_approval(
            db=db,
            user=user,
            confirmation_id=confirmation_id,
            approved_amount=Decimal("2499.00"),
        )

    assert exc.value.status_code == 400
    assert "does not match" in exc.value.detail.lower()

    # Order must still be rejected.
    with pytest.raises(HTTPException) as place_exc:
        place_order(
            db=db,
            user=user,
            confirmation_id=confirmation_id,
        )

    assert place_exc.value.status_code == 403


def test_expired_confirmation_cannot_place_order(db, test_records):
    user = test_records["user"]

    preview = create_order_preview(
        db, test_records, Decimal("120.00")
    )

    from app.models.order_confirmation import OrderConfirmation
    from app.core.order_security import hash_confirmation_id

    confirmation = (
        db.query(OrderConfirmation)
        .filter(
            OrderConfirmation.confirmation_hash
            == hash_confirmation_id(preview["confirmation_id"]),
            OrderConfirmation.user_id == user.id,
        )
        .first()
    )

    assert confirmation is not None

    confirmation.expires_at = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    )
    db.commit()

    with pytest.raises(HTTPException) as exc:
        place_order(
            db=db,
            user=user,
            confirmation_id=preview["confirmation_id"],
        )

    assert exc.value.status_code == 400
    assert "expired" in exc.value.detail.lower()


def test_low_value_order_succeeds_with_first_approval(
    db, test_records
):
    user = test_records["user"]

    preview = create_order_preview(
        db, test_records, Decimal("120.00")
    )

    confirmation_id = preview["confirmation_id"]

    record_user_approval(
        db=db,
        user=user,
        confirmation_id=confirmation_id,
    )

    order = place_order(
        db=db,
        user=user,
        confirmation_id=confirmation_id,
    )

    assert order is not None
    assert order.status == "PLACED"
    assert order.total_amount == Decimal("120.00")
