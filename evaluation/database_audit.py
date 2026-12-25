
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

REPORT = ROOT / "evaluation" / "reports" / "stage2_traceable_results.json"

base_url = make_url(os.environ["DATABASE_URL"])

databases = ["twiggy_genie", "twiggy_genie_test"]

with open(REPORT, encoding="utf-8") as f:
    report = json.load(f)

user_ids = [
    item["user_id"]
    for item in report["results"]
    if item.get("user_id")
]

def main():
    print("Evaluation user IDs:", len(user_ids))

    for database in databases:
        engine = create_engine(
            base_url.set(database=database),
            echo=False
        )

        try:
            with engine.connect() as conn:
                current_db = conn.execute(
                    text("SELECT current_database()")
                ).scalar_one()

                found = 0

                for user_id in user_ids:
                    exists = conn.execute(
                        text("""
                            SELECT EXISTS(
                                SELECT 1
                                FROM users
                                WHERE id = CAST(:user_id AS uuid)
                            )
                        """),
                        {"user_id": user_id}
                    ).scalar_one()

                    if exists:
                        found += 1

                print("\nDatabase:", current_db)
                print("Evaluation users found:", found)
                print("Evaluation users missing:", len(user_ids) - found)

        finally:
            engine.dispose()

if __name__ == "__main__":
    main()
