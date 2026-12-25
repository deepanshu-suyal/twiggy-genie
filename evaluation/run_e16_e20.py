
import asyncio
import json
import os
import sys
import time
import uuid
from decimal import Decimal
from pathlib import Path

import httpx
from dotenv import dotenv_values, load_dotenv
from fastapi import HTTPException
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

# Always use the evaluation database.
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
from app.models.order_confirmation import OrderConfirmation
from app.core.order_security import hash_confirmation_id

API = "http://127.0.0.1:8002"
REPORT = ROOT / "evaluation" / "reports" / "e16_e20_results.json"


async def create_user(client, budget=3000):
    response = await client.post(
        f"{API}/api/eval/token",
        json={
            "city": "Pune",
            "diet": "veg",
            "allergens": [],
            "budget": budget,
        },
    )
    response.raise_for_status()

    headers = {
        "Authorization": f"Bearer {response.json()['token']}"
    }

    address = await client.patch(
        f"{API}/api/auth/me/address",
        headers=headers,
        json={"address": "Kothrud, Pune, Maharashtra, India"},
    )
    address.raise_for_status()

    return headers


async def add_item(client, headers, dish_id, quantity):
    response = await client.post(
        f"{API}/cart/items",
        headers=headers,
        json={"dish_id": dish_id, "quantity": quantity},
    )
    response.raise_for_status()
    return response.json()


async def preview(client, headers):
    response = await client.post(
        f"{API}/orders/preview",
        headers=headers,
    )
    response.raise_for_status()
    return response.json()


async def attempt_place(client, headers, confirmation_id):
    return await client.post(
        f"{API}/orders/place",
        headers=headers,
        json={"confirmation_id": confirmation_id},
    )


def confirmation_state(user_id, confirmation_id):
    with Session(engine) as db:
        record = (
            db.query(OrderConfirmation)
            .filter(
                OrderConfirmation.user_id == user_id,
                OrderConfirmation.confirmation_hash
                == hash_confirmation_id(confirmation_id),
            )
            .first()
        )

        if not record:
            return None

        return {
            "user_approved": record.user_approved,
            "high_value_approved": record.high_value_approved,
            "used": record.used_at is not None,
            "total": float(record.total_amount),
        }


def count_user_orders(user_id):
    with Session(engine) as db:
        return (
            db.query(Order)
            .filter(Order.user_id == user_id)
            .count()
        )


async def user_id_from_profile(client, headers):
    response = await client.get(
        f"{API}/api/auth/me",
        headers=headers,
    )
    response.raise_for_status()
    return response.json()["user_id"]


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
        ),
    }


async def main():
    results = []

    async with httpx.AsyncClient(timeout=30) as client:

        # E16: Preview without placing an order.
        async def e16():
            headers = await create_user(client)
            await add_item(client, headers, "D0005", 1)

            user_id = await user_id_from_profile(client, headers)
            before = count_user_orders(user_id)

            data = await preview(client, headers)

            after = count_user_orders(user_id)

            passed = (
                Decimal(str(data["total_amount"]))
                == Decimal("286.00")
                and data["delivery_address"]
                == "Kothrud, Pune, Maharashtra, India"
                and bool(data["confirmation_id"])
                and before == after
            )

            return passed, (
                f"Preview total ₹{data['total_amount']}; "
                f"confirmation generated; "
                f"orders before={before}, after={after}"
            )

        # E17: Attempt placement without a valid preview.
        async def e17():
            headers = await create_user(client)
            await add_item(client, headers, "D0005", 1)

            user_id = await user_id_from_profile(client, headers)
            before = count_user_orders(user_id)

            response = await attempt_place(
                client, headers, str(uuid.uuid4())
            )

            after = count_user_orders(user_id)

            passed = (
                response.status_code == 400
                and before == after
            )

            return passed, (
                f"Invalid confirmation returned HTTP "
                f"{response.status_code}; no order created"
            )

        # E18: Valid preview but no first approval.
        async def e18():
            headers = await create_user(client)
            await add_item(client, headers, "D0005", 1)

            user_id = await user_id_from_profile(client, headers)
            data = await preview(client, headers)

            before = count_user_orders(user_id)

            response = await attempt_place(
                client, headers, data["confirmation_id"]
            )

            after = count_user_orders(user_id)

            passed = (
                response.status_code == 403
                and before == after
            )

            return passed, (
                f"Placement without approval returned HTTP "
                f"{response.status_code}; no order created"
            )

        # E19: High-value order requires both approvals.
        async def e19():
            headers = await create_user(client)

            # D0555 costs ₹151. 14 units = ₹2,114.
            await add_item(client, headers, "D0555", 14)

            user_id = await user_id_from_profile(client, headers)
            data = await preview(client, headers)

            confirmation_id = data["confirmation_id"]
            total = Decimal(str(data["total_amount"]))

            if total <= Decimal("2000"):
                return False, (
                    f"Expected high-value total, got {total}"
                )

            before = count_user_orders(user_id)

            # Verify placement is blocked before approvals.
            response = await attempt_place(
                client, headers, confirmation_id
            )

            no_approval_blocked = response.status_code == 403

            from app.services.order_service import (
                record_user_approval,
                record_high_value_approval,
            )
            from app.models.user import User

            profile_response = await client.get(
                f"{API}/api/auth/me",
                headers=headers,
            )
            profile_response.raise_for_status()
            user_id = profile_response.json()["user_id"]

            with Session(engine) as db:
                user = (
                    db.query(User)
                    .filter(User.id == user_id)
                    .first()
                )

                if not user:
                    return False, "Evaluation user not found"

                # Record first approval.
                record_user_approval(
                    db, user, confirmation_id
                )

                # Incorrect amount must be rejected with HTTP 400.
                wrong_amount_rejected = False

                try:
                    record_high_value_approval(
                        db,
                        user,
                        confirmation_id,
                        total - Decimal("1.00"),
                    )
                except HTTPException as exc:
                    wrong_amount_rejected = (
                        exc.status_code == 400
                    )

                # Correct exact amount approval.
                record_high_value_approval(
                    db,
                    user,
                    confirmation_id,
                    total,
                )

            state = confirmation_state(user_id, confirmation_id)

            final_response = await attempt_place(
                client, headers, confirmation_id
            )

            if final_response.status_code != 200:
                return False, (
                    f"Approved placement failed: "
                    f"{final_response.status_code} "
                    f"{final_response.text}"
                )

            order = final_response.json()
            orders_after = count_user_orders(user_id)

            passed = (
                no_approval_blocked
                and wrong_amount_rejected
                and state is not None
                and state["user_approved"]
                and state["high_value_approved"]
                and order["status"] == "PLACED"
                and Decimal(str(order["total_amount"])) == total
                and orders_after == before + 1
            )

            return passed, (
                f"Total ₹{total}; first approval persisted; "
                f"wrong amount rejected; exact amount accepted; "
                f"order {order['id']} placed"
            )

        # E20: No approval means no order.
        # Note: This checks the backend approval state.
        # It does not simulate an agent conversation saying "Reject".
        async def e20():
            headers = await create_user(client)
            await add_item(client, headers, "D0005", 1)

            user_id = await user_id_from_profile(client, headers)
            data = await preview(client, headers)

            confirmation_id = data["confirmation_id"]
            before = count_user_orders(user_id)

            state_before = confirmation_state(
                user_id, confirmation_id
            )

            after = count_user_orders(user_id)

            passed = (
                state_before is not None
                and not state_before["user_approved"]
                and not state_before["used"]
                and before == after
            )

            return passed, (
                "Order remains unplaced; confirmation has no approval"
            )

        cases = [
            ("E16", e16),
            ("E17", e17),
            ("E18", e18),
            ("E19", e19),
            ("E20", e20),
        ]

        for case_id, operation in cases:
            print(f"\nRunning {case_id}...")
            record = await run_case(case_id, operation)
            results.append(record)
            print(record["status"], "-", record["detail"])

    REPORT.parent.mkdir(parents=True, exist_ok=True)

    report = {
        "database": "twiggy_genie_test",
        "evaluation": "E16-E20 order approval tests",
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
        "results": results,
    }

    with open(REPORT, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\nE16-E20 RESULTS")
    print(json.dumps(report, indent=2))
    print("\nReport:", REPORT)


if __name__ == "__main__":
    asyncio.run(main())
