
from sqlalchemy import text
from app.database.session import engine

with engine.connect() as conn:
    result = conn.execute(
        text("SELECT id, name FROM dishes WHERE id = :dish_id"),
        {"dish_id": "D0003"}
    )

    print(result.fetchone())
