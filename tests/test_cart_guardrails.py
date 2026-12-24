
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.services.cart_service import validate_dish_for_user


def make_user(diet="veg", allergens=None):
    profile = SimpleNamespace(
        diet=diet,
        allergens=allergens or [],
    )

    return SimpleNamespace(profile=profile)


def make_dish(
    veg_type="veg",
    jain_friendly=False,
    allergens=None,
):
    return SimpleNamespace(
        veg_type=veg_type,
        jain_friendly=jain_friendly,
        allergens=allergens or [],
    )


def test_vegetarian_accepts_veg_dish():
    validate_dish_for_user(
        make_dish(veg_type="veg"),
        make_user(diet="veg"),
    )


def test_vegetarian_rejects_egg_dish():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(veg_type="egg"),
            make_user(diet="veg"),
        )


def test_vegetarian_rejects_nonveg_dish():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(veg_type="nonveg"),
            make_user(diet="veg"),
        )


def test_eggetarian_accepts_egg_dish():
    validate_dish_for_user(
        make_dish(veg_type="egg"),
        make_user(diet="eggetarian"),
    )


def test_eggetarian_rejects_nonveg_dish():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(veg_type="nonveg"),
            make_user(diet="eggetarian"),
        )


def test_jain_rejects_non_jain_dish():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(
                veg_type="veg",
                jain_friendly=False,
            ),
            make_user(diet="jain"),
        )


def test_jain_accepts_jain_friendly_dish():
    validate_dish_for_user(
        make_dish(
            veg_type="veg",
            jain_friendly=True,
        ),
        make_user(diet="jain"),
    )


def test_allergen_matching_is_case_insensitive():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(
                allergens=["Peanuts"],
            ),
            make_user(
                diet="veg",
                allergens=[" peanuts "],
            ),
        )


def test_missing_profile_is_rejected():
    user = SimpleNamespace(profile=None)

    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(),
            user,
        )


def test_unknown_dish_type_is_rejected():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(veg_type="unknown"),
            make_user(),
        )
