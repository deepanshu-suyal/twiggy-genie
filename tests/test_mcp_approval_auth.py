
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
    app_secret = os.getenv("TWIGGY_MCP_APP_SECRET")

    assert token, "TWIGGY_ACCESS_TOKEN missing"
    assert app_secret, "TWIGGY_MCP_APP_SECRET missing"

    async with httpx2.AsyncClient(
        headers={
            "Authorization": f"Bearer {token}",
            "X-Twiggy-App-Secret": app_secret,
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
                    "user_approved": False,
                    "high_value_approved": False
                }
            )

            response = json.loads(result.content[0].text)

            print("Approval test response:", response)

            assert response["success"] is False
            assert response["error"] == "User approval is required."

            print("PASSED: Order rejected without user approval.")


if __name__ == "__main__":
    asyncio.run(main())
