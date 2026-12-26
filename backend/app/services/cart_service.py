
import re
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
    remove_cart_item,
)


def normalize_value(value):
    """Normalize text for consistent comparisons."""
    if not isinstance(value, str):
        return ""

    return " ".join(value.strip().lower().split())


def normalize_allergen_name(value):
    """
    Normalize allergen names into a canonical form.

    Examples:
    tree nut, tree nuts, tree_nut, tree-nut -> tree_nut
    peanuts, peanut -> peanut
    """

    if not isinstance(value, str):
        return ""

    allergen = value.strip().lower()
    allergen = re.sub(r"[\s-]+", "_", allergen)
    allergen = re.sub(r"_+", "_", allergen)
    allergen = allergen.strip("_")

    aliases = {
        "peanuts": "peanut",
        "peanut": "peanut",
        "groundnut": "peanut",
        "groundnuts": "peanut",

        "milk": "dairy",
        "dairy": "dairy",
        "milk_products": "dairy",

        "tree_nut": "tree_nut",
        "tree_nuts": "tree_nut",
        "treenut": "tree_nut",
        "treenuts": "tree_nut",

        "nuts": "tree_nut",

        "gluten": "gluten",
        "wheat": "gluten",

        "soy": "soy",
        "soya": "soy",
        "soybean": "soy",
        "soybeans": "soy",

        "shellfish": "shellfish",
        "crustaceans": "shellfish",

        "egg": "egg",
        "eggs": "egg",

        "sesame": "sesame",
        "sesame_seeds": "sesame",
    }

    return aliases.get(allergen, allergen)


def normalize_allergens(values):
    """Return a set of canonical allergen names."""

    normalized = set()

    if isinstance(values, str):
        values = [values]

    for value in values or []:
        allergen = normalize_allergen_name(value)

        if allergen:
            normalized.add(allergen)

    return normalized


def validate_dish_for_user(dish: Dish, user: User):
    """Validate dietary restrictions and allergens."""

    profile = user.profile

    if not profile:
        raise HTTPException(
            status_code=400,
            detail="User profile not found",
        )

    # 1. Validate dietary preference
    diet = normalize_value(profile.diet)
    veg_type = normalize_value(dish.veg_type)

    allowed_diets = {
        "veg",
        "jain",
        "eggetarian",
        "nonveg",
    }

    allowed_dish_types = {
        "veg",
        "egg",
        "nonveg",
    }

    if diet and diet not in allowed_diets:
        raise HTTPException(
            status_code=400,
            detail="Unsupported dietary preference",
        )

    if veg_type not in allowed_dish_types:
        raise HTTPException(
            status_code=400,
            detail="Dish dietary information is missing or invalid",
        )

    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail="This dish does not match your vegetarian diet",
        )

    if diet == "jain":
        if veg_type != "veg" or not dish.jain_friendly:
            raise HTTPException(
                status_code=400,
                detail="This dish is not suitable for a Jain diet",
            )

    if diet == "eggetarian" and veg_type == "nonveg":
        raise HTTPException(
            status_code=400,
            detail="Non-vegetarian dishes are not allowed",
        )

    # 2. Validate allergens
    user_allergens = normalize_allergens(
        profile.allergens
    )

    dish_allergens = normalize_allergens(
        dish.allergens
    )

    matching_allergens = user_allergens.intersection(
        dish_allergens
    )

    if matching_allergens:
        raise HTTPException(
            status_code=400,
            detail=(
                "Dish contains your restricted allergen(s): "
                + ", ".join(sorted(matching_allergens))
            ),
        )


def validate_quantity(quantity: int):
    if not isinstance(quantity, int) or isinstance(quantity, bool):
        raise HTTPException(
            status_code=400,
            detail="Quantity must be an integer",
        )

    if quantity < 1 or quantity > 20:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be between 1 and 20",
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
    quantity: int,
):
    validate_quantity(quantity)

    dish = (
        db.query(Dish)
        .filter(Dish.id == dish_id)
        .first()
    )

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found",
        )

    validate_dish_for_user(dish, user)

    try:
        cart = get_or_create_cart(db, user)

        add_cart_item(
            db=db,
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=quantity,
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
    quantity: int,
):
    validate_quantity(quantity)

    cart = get_active_cart(db, user.id)

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Active cart not found",
        )

    item = get_cart_item(db, cart.id, dish_id)

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found",
        )

    validate_dish_for_user(item.dish, user)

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
    dish_id: str,
):
    cart = get_active_cart(db, user.id)

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Active cart not found",
        )

    item = get_cart_item(db, cart.id, dish_id)

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found",
        )

    try:
        remove_cart_item(db, item)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_active_cart(db, user.id)


def clear_cart(db: Session, user: User):
    """Remove all items from the authenticated user's active cart."""

    cart = get_active_cart(db, user.id)

    if not cart:
        return None

    try:
        for item in list(cart.items):
            db.delete(item)

        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_active_cart(db, user.id)
