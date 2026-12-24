
import pytest
from fastapi import HTTPException

from app.models.cart import Cart, CartItem
from app.services.cart_service import (
    add_item_to_cart,
    change_item_quantity,
)


def get_user_cart(db, user):
    return (
        db.query(Cart)
        .filter(
            Cart.user_id == user.id,
            Cart.status == "active",
        )
        .first()
    )


def test_valid_vegetarian_dish_can_be_added(db, test_records):
    user = test_records["user"]
    dish = test_records["dish"]

    cart = add_item_to_cart(
        db=db,
        user=user,
        dish_id=dish.id,
        quantity=2,
    )

    assert cart is not None
    assert len(cart.items) == 1
    assert cart.items[0].dish_id == dish.id
    assert cart.items[0].quantity == 2


def test_vegetarian_user_cannot_add_egg_dish(db, test_records):
    user = test_records["user"]
    dish = test_records["dish"]

    dish.veg_type = "egg"
    db.commit()

    with pytest.raises(HTTPException) as exc:
        add_item_to_cart(
            db=db,
            user=user,
            dish_id=dish.id,
            quantity=1,
        )

    assert exc.value.status_code == 400
    assert get_user_cart(db, user) is None


def test_allergen_rejection_does_not_create_cart(db, test_records):
    user = test_records["user"]
    dish = test_records["dish"]

    user.profile.allergens = ["peanuts"]
    dish.allergens = ["Peanuts"]
    db.commit()

    with pytest.raises(HTTPException) as exc:
        add_item_to_cart(
            db=db,
            user=user,
            dish_id=dish.id,
            quantity=1,
        )

    assert exc.value.status_code == 400
    assert get_user_cart(db, user) is None


def test_quantity_update_revalidates_diet(db, test_records):
    user = test_records["user"]
    dish = test_records["dish"]

    # Initially, the vegetarian dish is allowed.
    add_item_to_cart(
        db=db,
        user=user,
        dish_id=dish.id,
        quantity=2,
    )

    cart = get_user_cart(db, user)
    item = (
        db.query(CartItem)
        .filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish.id,
        )
        .first()
    )

    assert item.quantity == 2

    # Simulate a changed dish classification.
    dish.veg_type = "egg"
    db.commit()

    with pytest.raises(HTTPException) as exc:
        change_item_quantity(
            db=db,
            user=user,
            dish_id=dish.id,
            quantity=5,
        )

    assert exc.value.status_code == 400

    # The rejected update must not change the quantity.
    db.refresh(item)
    assert item.quantity == 2


def test_invalid_quantity_is_rejected(db, test_records):
    user = test_records["user"]
    dish = test_records["dish"]

    with pytest.raises(HTTPException) as exc:
        add_item_to_cart(
            db=db,
            user=user,
            dish_id=dish.id,
            quantity=21,
        )

    assert exc.value.status_code == 400
    assert get_user_cart(db, user) is None
