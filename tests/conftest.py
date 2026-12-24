
# tests/conftest.py

import os
import uuid
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.database.base import Base

from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.cart import Cart, CartItem
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.order_confirmation import OrderConfirmation


# --------------------------------------------------
# 1. DATABASE CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

original_url = os.getenv("DATABASE_URL")

if not original_url:
    raise RuntimeError("DATABASE_URL is missing.")

original_db_url = make_url(original_url)

# Safety check: Never run tests against production/dev DB.
if original_db_url.database != "twiggy_genie":
    raise RuntimeError(
        "Expected DATABASE_URL to point to twiggy_genie. "
        "Refusing to configure the test database."
    )

# Use a separate test database.
TEST_DATABASE_URL = original_db_url.set(
    database="twiggy_genie_test"
)

test_engine = create_engine(TEST_DATABASE_URL)

TestSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    expire_on_commit=False,
)


# --------------------------------------------------
# 2. DATABASE SESSION FIXTURE
# --------------------------------------------------

@pytest.fixture
def db():
    session = TestSessionLocal()

    try:
        yield session
    finally:
        session.close()


# --------------------------------------------------
# 3. TEST RECORDS FIXTURE
# --------------------------------------------------

@pytest.fixture
def test_records(db):

    suffix = uuid.uuid4().hex[:9].upper()

    restaurant_id = f"R{suffix}"
    dish_id = f"D{suffix}"

    # Create test user.
    user = User(
        email=f"test_{suffix.lower()}@example.com",
        password_hash="test-password-hash",
        is_active=True,
    )

    # Create test restaurant.
    restaurant = Restaurant(
        id=restaurant_id,
        name="Integration Test Restaurant",
        city="Bengaluru",
        cuisine="South Indian",
        description="Test restaurant",
        lat=12.971600,
        lng=77.594600,
        rating=4.5,
        open_hours="09:00-22:00",
        is_open=True,
        price_band=2,
    )

    # Create test dish.
    dish = Dish(
        id=dish_id,
        restaurant_id=restaurant_id,
        name="Test Masala Dosa",
        veg_type="veg",
        jain_friendly=True,
        spice_level=2,
        allergens=[],
        price=120.00,
        prep_minutes=15,
        rating=4.5,
    )

    # Create user profile.
    user.profile = UserProfile(
        city="Bengaluru",
        diet="veg",
        allergens=[],
        default_budget=500.00,
    )

    # Save records.
    db.add_all([restaurant, user])
    db.flush()

    db.add(dish)
    db.commit()

    records = {
        "user": user,
        "restaurant": restaurant,
        "dish": dish,
    }

    yield records

    # --------------------------------------------------
    # 4. CLEANUP
    # --------------------------------------------------

    # Roll back any unfinished transaction.
    db.rollback()

    # Delete cart items.
    db.query(CartItem).filter(
        CartItem.dish_id == dish_id
    ).delete(synchronize_session=False)

    # Delete order confirmations.
    db.query(OrderConfirmation).filter(
        OrderConfirmation.user_id == user.id
    ).delete(synchronize_session=False)

    # Delete order items belonging to this user's orders.
    db.query(OrderItem).filter(
        OrderItem.order_id.in_(
            db.query(Order.id).filter(
                Order.user_id == user.id
            )
        )
    ).delete(synchronize_session=False)

    # Delete orders.
    db.query(Order).filter(
        Order.user_id == user.id
    ).delete(synchronize_session=False)

    # Delete carts.
    db.query(Cart).filter(
        Cart.user_id == user.id
    ).delete(synchronize_session=False)

    # Delete user.
    db.query(User).filter(
        User.id == user.id
    ).delete(synchronize_session=False)

    # Delete dish.
    db.query(Dish).filter(
        Dish.id == dish_id
    ).delete(synchronize_session=False)

    # Delete restaurant.
    db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).delete(synchronize_session=False)

    db.commit()
