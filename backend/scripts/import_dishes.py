import csv
from pathlib import Path
from decimal import Decimal

from sqlalchemy.orm import Session

from app.database.session import engine
from app.models.dish import Dish


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CSV_FILE = (
    PROJECT_ROOT
    / "dataset"
    / "dishes.csv"
)


def import_dishes():

    with open(CSV_FILE, "r", encoding="utf-8", newline="") as file:

        reader = csv.DictReader(file)

        with Session(engine) as session:

            count = 0

            for row in reader:

                # Convert semicolon-separated allergens into a list
                allergens = [
                    item.strip()
                    for item in row["allergens"].split(";")
                    if item.strip()
                ]

                dish = Dish(
                    id=row["id"],
                    restaurant_id=row["restaurant_id"],
                    name=row["name"],
                    veg_type=row["veg_type"],
                    jain_friendly=row["jain_friendly"].strip().lower() == "true",
                    spice_level=int(row["spice_level"]),
                    allergens=allergens,
                    price=Decimal(row["price"]),
                    prep_minutes=int(row["prep_minutes"]),
                    rating=Decimal(row["rating"])
                )

                session.merge(dish)
                count += 1

            session.commit()

    print(f"Successfully imported {count} dishes!")


if __name__ == "__main__":
    import_dishes()