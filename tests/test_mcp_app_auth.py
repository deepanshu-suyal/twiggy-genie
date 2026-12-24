
import asyncio
import json
import os

import httpx2
from dotenv import load_dotenv
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

load_dotenv()


async def main():
    token = os.getenv("TWIGGY_ACCESS_TOKEN")

    # Deliberately omit X-Twiggy-App-Secret
    async with httpx2.AsyncClient(
        headers={
            "Authorization": f"Bearer {token}"
        },
        timeout=30.0
    ) as http_client:

        transport = streamable_http_client(
            "http://127.0.0.1:8001/mcp",
            http_client=http_client
        )

        async with Client(transport) as client:
            result = await client.call_tool(
                "place_order",
                {
                    "confirmation_id": "FAKE-CONFIRMATION-ID",
                    "user_approved": True,
                    "high_value_approved": True
                }
            )

            response = json.loads(result.content[0].text)

            print("Security test response:", response)

            assert response["success"] is False
            assert (
                response["error"]
                == "Trusted application authorization required."
            )

            print("PASSED: Unauthorized MCP order placement rejected.")


if __name__ == "__main__":
    asyncio.run(main())
