
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from alembic import command
from alembic.config import Config

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"

sys.path.insert(0, str(BACKEND))
load_dotenv(ROOT / ".env")

original_url = os.getenv("DATABASE_URL")

if not original_url:
    raise ValueError("DATABASE_URL is missing from .env")

original = make_url(original_url)

# Safety check: never modify the original database.
if original.database != "twiggy_genie":
    raise RuntimeError(
        "Expected the original database to be twiggy_genie. Stopping."
    )

test_url = original.set(database="twiggy_genie_test")

# Alembic's env.py reads DATABASE_URL.
os.environ["DATABASE_URL"] = test_url.render_as_string(
    hide_password=False
)

# Import only the two base models needed by the existing migrations.
from app.models.restaurant import Restaurant
from app.models.dish import Dish

print("Target database: twiggy_genie_test")

# Create the missing parent tables before running Alembic.
engine = create_engine(test_url)

with engine.begin() as connection:
    Restaurant.__table__.create(connection, checkfirst=True)
    Dish.__table__.create(connection, checkfirst=True)

engine.dispose()

print("Base tables created or already present.")
print("Starting Alembic migrations...")

config = Config(str(ROOT / "alembic.ini"))
config.set_main_option(
    "sqlalchemy.url",
    test_url.render_as_string(hide_password=False).replace("%", "%%")
)

command.upgrade(config, "head")

print("Test database migrations completed successfully.")
