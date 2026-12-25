
import json
import os
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session


# Project paths
ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = ROOT / "dataset"

# Read the original database URL without printing credentials.
env_values = dotenv_values(ROOT / ".env")
original_database_url = env_values.get("DATABASE_URL")

if not original_database_url:
    raise RuntimeError("DATABASE_URL is missing from the root .env file.")

original_url = make_url(original_database_url)

# Only allow the dedicated evaluation database.
if original_url.database != "twiggy_genie":
    raise RuntimeError(
        "Expected the original .env database to be 'twiggy_genie'."
    )

test_url = original_url.set(database="twiggy_genie_test")
os.environ["DATABASE_URL"] = test_url.render_as_string(
    hide_password=False
)

# Import models only after setting DATABASE_URL.
from app.models.restaurant import Restaurant
from app.models.dish import Dish


def load_json(filename):
    path = DATASET_DIR / filename

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError(f"{filename} must contain a JSON list.")

    return data


def validate_dataset(restaurants, dishes):
    restaurant_ids = [item["id"] for item in restaurants]
    dish_ids = [item["id"] for item in dishes]

    if len(restaurant_ids) != len(set(restaurant_ids)):
        raise ValueError("Duplicate restaurant IDs found.")

    if len(dish_ids) != len(set(dish_ids)):
        raise ValueError("Duplicate dish IDs found.")

    known_restaurant_ids = set(restaurant_ids)

    for dish in dishes:
        if dish["restaurant_id"] not in known_restaurant_ids:
            raise ValueError(
                f"Dish {dish['id']} references an unknown restaurant."
            )

    restaurant_fields = set(Restaurant.__table__.columns.keys())
    dish_fields = set(Dish.__table__.columns.keys())

    for item in restaurants:
        if set(item) != restaurant_fields:
            raise ValueError(
                f"Restaurant fields mismatch for {item.get('id')}: "
                f"{set(item) ^ restaurant_fields}"
            )

    for item in dishes:
        if set(item) != dish_fields:
            raise ValueError(
                f"Dish fields mismatch for {item.get('id')}: "
                f"{set(item) ^ dish_fields}"
            )


def main():
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    validate_dataset(restaurants, dishes)

    if len(restaurants) != 120:
        raise ValueError(f"Expected 120 restaurants, got {len(restaurants)}.")

    if len(dishes) != 3000:
        raise ValueError(f"Expected 3000 dishes, got {len(dishes)}.")

    engine = create_engine(test_url, echo=False)

    try:
        with Session(engine) as session:
            restaurant_count = session.scalar(
                select(func.count()).select_from(Restaurant)
            )
            dish_count = session.scalar(
                select(func.count()).select_from(Dish)
            )

            if restaurant_count or dish_count:
                raise RuntimeError(
                    "Test database already contains restaurant or dish "
                    "records. Seeding stopped to avoid overwriting data."
                )

            # Insert restaurants first because dishes reference them.
            session.execute(
                insert(Restaurant).values(restaurants)
            )

            session.execute(
                insert(Dish).values(dishes)
            )

            session.commit()

            final_restaurants = session.scalar(
                select(func.count()).select_from(Restaurant)
            )
            final_dishes = session.scalar(
                select(func.count()).select_from(Dish)
            )

            print("\nDataset seeding completed.")
            print(f"Restaurants inserted: {final_restaurants}")
            print(f"Dishes inserted: {final_dishes}")
            print(f"Target database: {test_url.database}")

            if final_restaurants != 120 or final_dishes != 3000:
                raise RuntimeError("Final record count verification failed.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
