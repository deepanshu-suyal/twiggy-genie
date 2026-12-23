
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.dish import Dish
from app.models.user import User

from app.repositories.cart_repository import (
    get_active_cart,
    create_cart,
    get_cart_item,
    add_cart_item,
    update_cart_item,
    remove_cart_item
)


def validate_dish_for_user(dish: Dish, user: User):
    profile = user.profile

    if not profile:
        raise HTTPException(
            status_code=400,
            detail="User profile not found"
        )

    # Validate dietary preference
    diet = profile.diet
    veg_type = dish.veg_type.lower()

    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail="This dish does not match your vegetarian diet"
        )

    if diet == "jain" and (
        veg_type != "veg" or not dish.jain_friendly
    ):
        raise HTTPException(
            status_code=400,
            detail="This dish is not suitable for a Jain diet"
        )

    if diet == "eggetarian" and veg_type == "nonveg":
        raise HTTPException(
            status_code=400,
            detail="Non-vegetarian dishes are not allowed"
        )

    # Validate allergens
    user_allergens = {
        allergen.strip().lower()
        for allergen in profile.allergens
    }

    dish_allergens = {
        allergen.strip().lower()
        for allergen in dish.allergens
    }

    matching_allergens = user_allergens.intersection(
        dish_allergens
    )

    if matching_allergens:
        raise HTTPException(
            status_code=400,
            detail="Dish contains your restricted allergen(s)"
        )


def get_or_create_cart(db: Session, user: User):
    cart = get_active_cart(db, user.id)

    if not cart:
        cart = create_cart(db, user.id)

    return cart


def view_cart(db: Session, user: User):
    return get_or_create_cart(db, user)


def add_item_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int
):
    dish = (
        db.query(Dish)
        .filter(Dish.id == dish_id)
        .first()
    )

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    validate_dish_for_user(dish, user)

    try:
        cart = get_or_create_cart(db, user)

        add_cart_item(
            db=db,
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=quantity
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_active_cart(db, user.id)


def change_item_quantity(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int
):
    cart = get_active_cart(db, user.id)

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Active cart not found"
        )

    item = get_cart_item(db, cart.id, dish_id)

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    try:
        update_cart_item(db, item, quantity)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_active_cart(db, user.id)


def delete_item_from_cart(
    db: Session,
    user: User,
    dish_id: str
):
    cart = get_active_cart(db, user.id)

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Active cart not found"
        )

    item = get_cart_item(db, cart.id, dish_id)

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    try:
        remove_cart_item(db, item)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_active_cart(db, user.id)
