
import os
from pathlib import Path

import uvicorn
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parent.parent

# Read the development URL, then safely switch to the evaluation database.
env = dotenv_values(ROOT / ".env")
database_url = env.get("DATABASE_URL")

if not database_url:
    raise RuntimeError("DATABASE_URL not found in root .env")

url = make_url(database_url)

if url.database != "twiggy_genie":
    raise RuntimeError("Expected development database: twiggy_genie")

eval_url = url.set(database="twiggy_genie_test")
os.environ["DATABASE_URL"] = eval_url.render_as_string(
    hide_password=False
)

# Preserve other application settings from .env.
from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

print("Starting evaluation backend")
print("Database:", eval_url.database)
print("URL: http://127.0.0.1:8002")

uvicorn.run(
    "app.main:app",
    app_dir=str(ROOT / "backend"),
    host="127.0.0.1",
    port=8002,
    reload=False,
)
