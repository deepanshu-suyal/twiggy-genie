from sqlalchemy import text
from app.database.session import engine

query = text("""
    SELECT
        city,
        COUNT(*) AS total_restaurants,
        COUNT(*) FILTER (WHERE is_open = TRUE) AS open_restaurants,
        COUNT(DISTINCT cuisine) AS cuisine_types
    FROM restaurants
    GROUP BY city
    ORDER BY city
""")

with engine.connect() as conn:
    for row in conn.execute(query).mappings():
        print(dict(row))