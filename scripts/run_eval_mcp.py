
import os
import sys
from pathlib import Path

from dotenv import dotenv_values, load_dotenv
from sqlalchemy.engine import make_url

# Define project root first.
ROOT = Path(__file__).resolve().parent.parent

# Add project root to Python module search path.
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

# Read environment settings.
env = dotenv_values(ROOT / ".env")
database_url = env.get("DATABASE_URL")

if not database_url:
    raise RuntimeError("DATABASE_URL not found in root .env")

url = make_url(database_url)

if url.database != "twiggy_genie":
    raise RuntimeError("Expected development database: twiggy_genie")

eval_url = url.set(database="twiggy_genie_test")

# Set test database before importing application modules.
os.environ["DATABASE_URL"] = eval_url.render_as_string(
    hide_password=False
)

load_dotenv(ROOT / ".env")

from mcp_server.server import mcp

print("Starting evaluation MCP server")
print("Database:", eval_url.database)
print("MCP URL: http://127.0.0.1:8001/mcp")

mcp.run(
    transport="streamable-http",
    host="127.0.0.1",
    port=8001,
)
