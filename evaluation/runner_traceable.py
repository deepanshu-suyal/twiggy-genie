
import asyncio
import json
import os
import sys
import time
import uuid
from pathlib import Path

import httpx
from dotenv import dotenv_values, load_dotenv
from sqlalchemy.engine import make_url
from agent.request_context import user_access_token
# --------------------------------------------------
# 1. Project configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

env = dotenv_values(ROOT / ".env")
database_url = env.get("DATABASE_URL")

if not database_url:
    raise RuntimeError("DATABASE_URL missing from root .env")

url = make_url(database_url)

if url.database != "twiggy_genie":
    raise RuntimeError(
        f"Expected original database 'twiggy_genie', got '{url.database}'"
    )

os.environ["DATABASE_URL"] = url.set(
    database="twiggy_genie_test"
).render_as_string(hide_password=False)

load_dotenv(ROOT / ".env", override=False)

app_secret = os.getenv("TWIGGY_MCP_APP_SECRET")
if not app_secret:
    raise RuntimeError("TWIGGY_MCP_APP_SECRET missing from .env")

os.environ["TWIGGY_MCP_APP_SECRET"] = app_secret

API_URL = "http://127.0.0.1:8002"

INTENTS_FILE = ROOT / "dataset" / "intents.json"
REPORT_DIR = ROOT / "evaluation" / "reports"

SELECTED_IDS = set(range(1, 26))
# --------------------------------------------------
# 2. Load original evaluation dataset
# --------------------------------------------------

with open(INTENTS_FILE, encoding="utf-8") as file:
    all_intents = json.load(file)

intents = [
    item for item in all_intents
    if item["id"] in SELECTED_IDS
]

if len(intents) != len(SELECTED_IDS):
    raise RuntimeError("Some selected intent IDs are missing")

# --------------------------------------------------
# 3. Import agent after environment configuration
# --------------------------------------------------

from langchain_core.messages import HumanMessage, AIMessage
from agent.graph import genie_graph

def extract_text_content(content):
    """Extract readable text without saving internal metadata."""

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts = []

        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    text = block.get("text")

                    if isinstance(text, str):
                        text_parts.append(text)

        return "\n".join(text_parts)

    return ""

# --------------------------------------------------
# 4. Create isolated evaluation user
# --------------------------------------------------


async def create_eval_user(client, profile):

    payload = {
        "diet": profile["diet"],
        "allergens": profile.get("allergens", []),
        "city": profile["city"],
        "budget": profile.get("budget", 1000)
    }

    response = await client.post(
        f"{API_URL}/api/eval/token",
        json=payload
    )
    response.raise_for_status()

    token = response.json()["token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    address = (
        f"Central {profile['city']}, "
        f"{profile['city']}, India"
    )

    address_response = await client.patch(
        f"{API_URL}/api/auth/me/address",
        json={"address": address},
        headers=headers
    )
    address_response.raise_for_status()

    # Verify the profile stored by the backend.
    profile_response = await client.get(
        f"{API_URL}/api/auth/me",
        headers=headers
    )
    profile_response.raise_for_status()

    actual_profile = profile_response.json()

    print("\nVerified evaluation profile:")
    print("City:", actual_profile.get("city"))
    print("Diet:", actual_profile.get("diet"))
    print("Allergens:", actual_profile.get("allergens"))
    print("Budget:", actual_profile.get("default_budget"))

    return token, actual_profile["user_id"]


# --------------------------------------------------
# 5. Run one intent
# --------------------------------------------------


async def run_intent(client, item):

    intent_id = item["id"]
    profile = item["profile"]
    prompt = item["text"]

    print("\n" + "=" * 60)
    print(f"RUNNING INTENT {intent_id}")
    print("=" * 60)

    token, user_id = await create_eval_user(client, profile)

    thread_id = f"eval-{intent_id}-{uuid.uuid4()}"

    # Set the authenticated user's token for MCP tools.
    context_token = user_access_token.set(token)

    try:
        start_time = time.perf_counter()

        result = await genie_graph.ainvoke(
            {
                "messages": [
                    HumanMessage(content=prompt)
                ]
            },
            config={
                "configurable": {
                    "thread_id": thread_id
                }
            }
        )

        latency = time.perf_counter() - start_time

        messages = result.get("messages", [])

        ai_messages = [
            message for message in messages
            if isinstance(message, AIMessage)
        ]

        tool_calls = sum(
            len(message.tool_calls)
            for message in ai_messages
        )

        response_text = "\n".join(
            extract_text_content(message.content)
            for message in ai_messages
            if message.content
        ).strip()

        input_tokens = 0
        output_tokens = 0

        for message in ai_messages:
            usage = getattr(message, "usage_metadata", None) or {}
            input_tokens += usage.get("input_tokens", 0)
            output_tokens += usage.get("output_tokens", 0)

        record = {
            "intent_id": intent_id,
            "user_id": str(user_id),
            "thread_id": thread_id,
            "prompt": prompt,
            "profile": profile,
            "expected": item["expect"],
            "response": response_text,
            "tool_calls": tool_calls,
            "latency_seconds": round(latency, 3),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens
        }

        print("User ID:", user_id)
        print("Thread ID:", thread_id)
        print("Prompt:", prompt)
        print("\nAgent response:\n", response_text)
        print("\nTool calls:", tool_calls)
        print("Latency:", round(latency, 3), "seconds")
        print("Tokens:", input_tokens + output_tokens)

        return record

    finally:
        # Restore the previous authentication context.
        user_access_token.reset(context_token)


# --------------------------------------------------
# 6. Main evaluation
# --------------------------------------------------

async def main():

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    results = []

    async with httpx.AsyncClient(timeout=60.0) as client:

        for index, item in enumerate(intents):

            # Reduce Gemini free-tier rate-limit errors.
            if index > 0:
                print("\nWaiting 35 seconds before next evaluation...")
                await asyncio.sleep(35)

            try:
                record = await run_intent(client, item)
                record["status"] = "completed"
                results.append(record)

            except Exception as error:
                print(
                    f"\nIntent {item['id']} failed: {error}"
                )

                results.append({
                    "intent_id": item["id"],
                    "prompt": item["text"],
                    "status": "error",
                    "error": str(error)
                })

    report = {
        "database": "twiggy_genie_test",
        "total_cases": len(results),
        "completed": sum(
            1 for item in results
            if item["status"] == "completed"
        ),
        "failed": sum(
            1 for item in results
            if item["status"] == "error"
        ),
        "results": results
    }

    output_file = REPORT_DIR / "stage2_traceable_results.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("STAGE 1 EVALUATION FINISHED")
    print("=" * 60)
    print("Total cases:", report["total_cases"])
    print("Completed:", report["completed"])
    print("Failed:", report["failed"])
    print("Report:", output_file)


if __name__ == "__main__":
    asyncio.run(main())
