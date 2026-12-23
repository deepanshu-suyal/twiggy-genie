import csv
from pathlib import Path

from sqlalchemy.orm import Session

from app.database.session import engine
from app.models.restaurant import Restaurant


# Locate the CSV file
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CSV_FILE = (
    PROJECT_ROOT
    / "dataset"
    / "restaurants.csv"
)


def import_restaurants():

    with open(CSV_FILE, "r", encoding="utf-8", newline="") as file:

        reader = csv.DictReader(file)

        with Session(engine) as session:

            count = 0

            for row in reader:

                restaurant = Restaurant(
                    id=row["id"],
                    name=row["name"],
                    city=row["city"],
                    cuisine=row["cuisine"],
                    description=row["description"],
                    lat=row["lat"],
                    lng=row["lng"],
                    rating=row["rating"],
                    open_hours=row["open_hours"],
                    is_open=row["is_open"].strip().lower() == "true",
                    price_band=int(row["price_band"])
                )

                session.merge(restaurant)
                count += 1

            session.commit()

    print(f"Successfully imported {count} restaurants!")


if __name__ == "__main__":
    import_restaurants()