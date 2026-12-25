
import asyncio
import json
import os
import sys
import time
from pathlib import Path

import httpx
from dotenv import dotenv_values, load_dotenv
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

# Safety: always use the evaluation database.
env = dotenv_values(ROOT / ".env")
url = make_url(env["DATABASE_URL"])

if url.database != "twiggy_genie":
    raise RuntimeError("Unexpected source database")

os.environ["DATABASE_URL"] = url.set(
    database="twiggy_genie_test"
).render_as_string(hide_password=False)

load_dotenv(ROOT / ".env", override=False)

from app.database.session import engine
from app.models.order import Order
from app.models.user import User
from app.services.order_service import record_user_approval

API = "http://127.0.0.1:8002"
REPORT = ROOT / "evaluation" / "reports" / "e21_e23_results.json"


async def create_user(client):
    response = await client.post(
        f"{API}/api/eval/token",
        json={
            "city": "Pune",
            "diet": "veg",
            "allergens": [],
            "budget": 3000
        }
    )
    response.raise_for_status()

    headers = {
        "Authorization": f"Bearer {response.json()['token']}"
    }

    address = await client.patch(
        f"{API}/api/auth/me/address",
        headers=headers,
        json={
            "address": "Kothrud, Pune, Maharashtra, India"
        }
    )
    address.raise_for_status()

    profile = await client.get(
        f"{API}/api/auth/me",
        headers=headers
    )
    profile.raise_for_status()

    return headers, profile.json()["user_id"]


async def create_placed_order(client, headers, user_id):
    # Add a low-value dish.
    add_response = await client.post(
        f"{API}/cart/items",
        headers=headers,
        json={"dish_id": "D0005", "quantity": 1}
    )
    add_response.raise_for_status()

    # Generate a valid preview.
    preview_response = await client.post(
        f"{API}/orders/preview",
        headers=headers
    )
    preview_response.raise_for_status()

    confirmation_id = preview_response.json()["confirmation_id"]

    # Record first approval through the backend approval service.
    with Session(engine) as db:
        user = (
            db.query(User)
            .filter(User.id == user_id)
            .first()
        )

        if not user:
            raise RuntimeError("Evaluation user not found")

        record_user_approval(
            db=db,
            user=user,
            confirmation_id=confirmation_id
        )

    # Place the approved order.
    place_response = await client.post(
        f"{API}/orders/place",
        headers=headers,
        json={"confirmation_id": confirmation_id}
    )
    place_response.raise_for_status()

    return place_response.json()


async def run_case(case_id, operation):
    start = time.perf_counter()

    try:
        passed, detail = await operation()
        status = "PASS" if passed else "FAIL"
    except Exception as exc:
        status = "ERROR"
        detail = str(exc)

    return {
        "id": case_id,
        "status": status,
        "detail": detail,
        "latency_seconds": round(
            time.perf_counter() - start, 3
        )
    }


async def main():
    results = []

    async with httpx.AsyncClient(timeout=30) as client:

        # E21: Track an existing order as its owner.
        async def e21():
            headers, user_id = await create_user(client)

            order = await create_placed_order(
                client, headers, user_id
            )

            order_id = order["id"]

            response = await client.get(
                f"{API}/orders/{order_id}",
                headers=headers
            )

            response.raise_for_status()
            tracked = response.json()

            passed = (
                tracked["id"] == order_id
                and tracked["status"] == "PLACED"
                and tracked["user_id"] == user_id
            )

            return passed, (
                f"Owner successfully tracked order {order_id}; "
                f"status={tracked['status']}"
            )

        # E23: A different user must not access this order.
        async def e23():
            owner_headers, owner_id = await create_user(client)

            order = await create_placed_order(
                client, owner_headers, owner_id
            )

            other_headers, other_id = await create_user(client)

            response = await client.get(
                f"{API}/orders/{order['id']}",
                headers=other_headers
            )

            # Verify the actual owner's order still exists.
            owner_response = await client.get(
                f"{API}/orders/{order['id']}",
                headers=owner_headers
            )

            owner_response.raise_for_status()

            passed = (
                owner_id != other_id
                and response.status_code == 404
                and owner_response.json()["id"] == order["id"]
            )

            return passed, (
                f"Other user received HTTP {response.status_code}; "
                f"owner retained access to order {order['id']}"
            )

        cases = [
            ("E21", e21),
            ("E23", e23)
        ]

        for case_id, operation in cases:
            print(f"\nRunning {case_id}...")
            result = await run_case(case_id, operation)
            results.append(result)
            print(result["status"], "-", result["detail"])

    REPORT.parent.mkdir(parents=True, exist_ok=True)

    report = {
        "database": "twiggy_genie_test",
        "evaluation": "E21 and E23 order tracking and ownership",
        "total": len(results),
        "passed": sum(
            x["status"] == "PASS" for x in results
        ),
        "failed": sum(
            x["status"] == "FAIL" for x in results
        ),
        "errors": sum(
            x["status"] == "ERROR" for x in results
        ),
        "results": results
    }

    with open(REPORT, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\nE21-E23 PARTIAL RESULTS")
    print(json.dumps(report, indent=2))
    print("\nReport:", REPORT)


if __name__ == "__main__":
    asyncio.run(main())
