
import sys
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = ROOT / "dataset"

# Load the production database URL
env = dotenv_values(ROOT / ".env")
database_url = env.get("DATABASE_URL")

if not database_url:
    raise RuntimeError("DATABASE_URL is missing from the root .env file.")

url = make_url(database_url)

# Safety checks: only allow the intended Neon production database
if url.database != "neondb":
    raise RuntimeError("Expected the production database name to be 'neondb'.")

if not url.host or not url.host.endswith(".neon.tech"):
    raise RuntimeError("The configured host is not a Neon database.")

if "-pooler." not in url.host:
    raise RuntimeError("Use the Neon pooled DATABASE_URL for this script.")

# Ensure backend/app can be imported
sys.path.insert(0, str(ROOT / "backend"))

from app.models.restaurant import Restaurant
from app.models.dish import Dish


def load_json(filename):
    path = DATASET_DIR / filename

    with path.open("r", encoding="utf-8") as file:
        data = __import__("json").load(file)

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
                f"Restaurant fields mismatch. "
                f"Expected: {restaurant_fields}, Got: {set(item)}"
            )

    for item in dishes:
        if set(item) != dish_fields:
            raise ValueError(
                f"Dish fields mismatch. "
                f"Expected: {dish_fields}, Got: {set(item)}"
            )


def main():
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    validate_dataset(restaurants, dishes)

    if len(restaurants) != 120:
        raise ValueError(
            f"Expected 120 restaurants, found {len(restaurants)}."
        )

    if len(dishes) != 3000:
        raise ValueError(
            f"Expected 3000 dishes, found {len(dishes)}."
        )

    engine = create_engine(url, echo=False, pool_pre_ping=True)

    try:
        with Session(engine) as session:
            with session.begin():
                restaurant_count = session.scalar(
                    select(func.count()).select_from(Restaurant)
                )

                dish_count = session.scalar(
                    select(func.count()).select_from(Dish)
                )

                if restaurant_count or dish_count:
                    raise RuntimeError(
                        "Production restaurants or dishes tables are not "
                        "empty. Seeding stopped to avoid duplicate data."
                    )

                session.execute(insert(Restaurant).values(restaurants))
                session.execute(insert(Dish).values(dishes))

                final_restaurants = session.scalar(
                    select(func.count()).select_from(Restaurant)
                )

                final_dishes = session.scalar(
                    select(func.count()).select_from(Dish)
                )

                if final_restaurants != 120 or final_dishes != 3000:
                    raise RuntimeError(
                        "Final database count verification failed."
                    )

                print("Production database seeded successfully!")
                print(f"Restaurants: {final_restaurants}")
                print(f"Dishes: {final_dishes}")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
