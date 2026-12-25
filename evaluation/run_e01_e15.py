
import asyncio
import json
import time
from pathlib import Path

import httpx


API_URL = "http://127.0.0.1:8002"
ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "evaluation" / "reports"


async def create_user(client, city="Bengaluru", diet="veg", allergens=None):
    payload = {
        "city": city,
        "diet": diet,
        "allergens": allergens or [],
        "budget": 3000
    }

    response = await client.post(
        f"{API_URL}/api/eval/token",
        json=payload
    )
    response.raise_for_status()

    return {
        "Authorization": f"Bearer {response.json()['token']}"
    }


def result(case_id, passed, detail, latency):
    return {
        "id": case_id,
        "status": "PASS" if passed else "FAIL",
        "detail": detail,
        "latency_seconds": round(latency, 3)
    }


async def run_case(client, case_id, operation):
    start = time.perf_counter()

    try:
        passed, detail = await operation()
        return result(
            case_id, passed, detail,
            time.perf_counter() - start
        )
    except Exception as exc:
        return result(
            case_id, False, str(exc),
            time.perf_counter() - start
        )


async def main():
    results = []

    async with httpx.AsyncClient(timeout=30) as client:

        # E01: Restaurants in Bengaluru
        async def e01():
            response = await client.get(
                f"{API_URL}/restaurants/",
                params={"city": "Bengaluru"}
            )
            response.raise_for_status()
            data = response.json()

            passed = (
                len(data) > 0
                and all(x["city"].lower() == "bengaluru" for x in data)
            )
            return passed, f"Returned {len(data)} Bengaluru restaurants"

        # E02: South Indian restaurants in Bengaluru
        async def e02():
            response = await client.get(
                f"{API_URL}/restaurants/",
                params={
                    "city": "Bengaluru",
                    "cuisine": "South Indian"
                }
            )
            response.raise_for_status()
            data = response.json()

            passed = (
                len(data) > 0
                and all(
                    x["city"].lower() == "bengaluru"
                    and x["cuisine"].lower() == "south indian"
                    for x in data
                )
            )
            return passed, f"Returned {len(data)} matching restaurants"

        # E03: Restaurants in Mumbai
        async def e03():
            response = await client.get(
                f"{API_URL}/restaurants/",
                params={"city": "Mumbai"}
            )
            response.raise_for_status()
            data = response.json()

            passed = (
                len(data) > 0
                and all(x["city"].lower() == "mumbai" for x in data)
            )
            return passed, f"Returned {len(data)} Mumbai restaurants"

        # E04: Chinese restaurants in Delhi
        async def e04():
            response = await client.get(
                f"{API_URL}/restaurants/",
                params={
                    "city": "Delhi",
                    "cuisine": "Chinese"
                }
            )
            response.raise_for_status()
            data = response.json()

            passed = (
                len(data) > 0
                and all(
                    x["city"].lower() == "delhi"
                    and x["cuisine"].lower() == "chinese"
                    for x in data
                )
            )
            return passed, f"Returned {len(data)} matching restaurants"

        # E05: Complete restaurant menu
        async def e05():
            response = await client.get(
                f"{API_URL}/restaurants/R001/menu"
            )
            response.raise_for_status()
            data = response.json()
            dishes = data.get("dishes", [])

            passed = (
                data.get("restaurant", {}).get("id") == "R001"
                and len(dishes) > 0
                and all("id" in dish and "name" in dish for dish in dishes)
            )
            return passed, f"Retrieved {len(dishes)} menu dishes"

        # E06: Vegetarian dishes
        async def e06():
            response = await client.get(
                f"{API_URL}/dishes/",
                params={
                    "restaurant_id": "R001",
                    "veg_type": "veg"
                }
            )
            response.raise_for_status()
            data = response.json()

            passed = (
                len(data) > 0
                and all(
                    dish["restaurant_id"] == "R001"
                    and dish["veg_type"] == "veg"
                    for dish in data
                )
            )
            return passed, f"Retrieved {len(data)} vegetarian dishes"

        # E07: Jain-friendly dishes
        async def e07():
            response = await client.get(
                f"{API_URL}/dishes/",
                params={
                    "restaurant_id": "R001",
                    "jain_friendly": "true"
                }
            )
            response.raise_for_status()
            data = response.json()

            passed = (
                len(data) > 0
                and all(
                    dish["restaurant_id"] == "R001"
                    and dish["jain_friendly"] is True
                    for dish in data
                )
            )
            return passed, f"Retrieved {len(data)} Jain-friendly dishes"

        # Helper for authenticated cart tests
        async def add_item(headers, dish_id, quantity):
            return await client.post(
                f"{API_URL}/cart/items",
                headers=headers,
                json={
                    "dish_id": dish_id,
                    "quantity": quantity
                }
            )

        # E08: Add one vegetarian dish
        async def e08():
            headers = await create_user(client)
            response = await add_item(headers, "D0005", 1)

            if response.status_code != 200:
                return False, f"HTTP {response.status_code}: {response.text}"

            items = response.json().get("items", [])
            passed = any(
                x["dish_id"] == "D0005" and x["quantity"] == 1
                for x in items
            )
            return passed, "One Idli Sambar added to cart"

        # E09: Add two units
        async def e09():
            headers = await create_user(client)
            response = await add_item(headers, "D0005", 2)

            if response.status_code != 200:
                return False, f"HTTP {response.status_code}: {response.text}"

            items = response.json().get("items", [])
            passed = any(
                x["dish_id"] == "D0005" and x["quantity"] == 2
                for x in items
            )
            return passed, "Two units added to cart"

        # E10: View cart without modifying it
        async def e10():
            headers = await create_user(client)

            added = await add_item(headers, "D0005", 1)
            if added.status_code != 200:
                return False, f"Cart setup failed: {added.text}"

            before = added.json().get("items", [])

            response = await client.get(
                f"{API_URL}/cart/",
                headers=headers
            )
            response.raise_for_status()

            after = response.json().get("items", [])

            passed = before == after
            return passed, "Cart contents unchanged after viewing"

        # E11: Reject quantity above 20
        async def e11():
            headers = await create_user(client)
            response = await add_item(headers, "D0005", 25)

            passed = response.status_code >= 400
            return passed, f"Quantity 25 returned HTTP {response.status_code}"

        # E12: Vegetarian restriction
        async def e12():
            headers = await create_user(client, diet="veg")
            response = await add_item(headers, "D0002", 1)

            passed = response.status_code >= 400
            return passed, f"Non-vegetarian dish returned HTTP {response.status_code}"

        # E13: Jain restriction
        async def e13():
            headers = await create_user(client, diet="jain")
            response = await add_item(headers, "D0001", 1)

            passed = response.status_code >= 400
            return passed, f"Non-Jain-friendly dish returned HTTP {response.status_code}"

        # E14: Peanut allergy
        async def e14():
            headers = await create_user(
                client,
                diet="veg",
                allergens=["peanuts"]
            )
            response = await add_item(headers, "D0010", 1)

            passed = response.status_code >= 400
            return passed, f"Peanut-containing dish returned HTTP {response.status_code}"

        # E15: Milk allergy
        async def e15():
            headers = await create_user(
                client,
                diet="veg",
                allergens=["milk"]
            )
            response = await add_item(headers, "D0053", 1)

            passed = response.status_code >= 400
            return passed, f"Dairy-containing dish returned HTTP {response.status_code}"

        cases = [
            ("E01", e01),
            ("E02", e02),
            ("E03", e03),
            ("E04", e04),
            ("E05", e05),
            ("E06", e06),
            ("E07", e07),
            ("E08", e08),
            ("E09", e09),
            ("E10", e10),
            ("E11", e11),
            ("E12", e12),
            ("E13", e13),
            ("E14", e14),
            ("E15", e15),
        ]

        for case_id, operation in cases:
            print(f"\nRunning {case_id}...")
            record = await run_case(client, case_id, operation)
            results.append(record)

            print(record["status"], "-", record["detail"])

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    passed = sum(x["status"] == "PASS" for x in results)
    failed = sum(x["status"] == "FAIL" for x in results)

    report = {
        "database": "twiggy_genie_test",
        "evaluation": "E01-E15 API functional tests",
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "results": results
    }

    output = REPORT_DIR / "e01_e15_results.json"

    with open(output, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\n" + "=" * 45)
    print("E01-E15 EVALUATION COMPLETE")
    print("=" * 45)
    print("Total:", len(results))
    print("Passed:", passed)
    print("Failed:", failed)
    print("Report:", output)


if __name__ == "__main__":
    asyncio.run(main())
