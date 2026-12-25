
import asyncio
import os

import httpx2

from dotenv import load_dotenv
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

load_dotenv()


async def main():

    token = os.getenv("TWIGGY_ACCESS_TOKEN")

    if not token:
        raise ValueError(
            "Set TWIGGY_ACCESS_TOKEN before running the client"
        )

    async with httpx2.AsyncClient(
        headers={
            "Authorization": f"Bearer {token}"
        },
        timeout=httpx2.Timeout(30.0, read=300.0)
    ) as http_client:

        transport = streamable_http_client(
            "http://127.0.0.1:8001/mcp",
            http_client=http_client
        )

        async with Client(transport) as client:

            # 1. List available tools
            tools = await client.list_tools()

            print("\nAvailable tools:")
            for tool in tools.tools:
                print("-", tool.name)

            # 2. Get current user profile
            print("\nGetting user profile...")

            profile_result = await client.call_tool(
                "get_my_profile",
                {}
            )

            print("\nUser Profile:")
            print(profile_result)

            # print("\nAdding dish to cart...")

            # add_result = await client.call_tool(
            #     "add_to_cart",
            #     {
            #         "dish_id": "D0001",
            #         "quantity": 2
            #     }
            # )

            # print("\nAdd to cart result:")
            # print(add_result)

            # Add dish through MCP
            print("\nAdding Idli Sambar through MCP...")

            add_result = await client.call_tool(
                "add_to_cart",
                {
                    "dish_id": "D0005",
                    "quantity": 1
                }
            )

            print("\nAdd to cart result:")
            print(add_result)
            # 2. View existing cart (read-only)
            print("\nViewing current cart...")

            cart_result = await client.call_tool(
                "view_cart",
                {}
            )

            print("\nCurrent cart:")
            print(cart_result)

            # 3. Preview order
            print("\nPreviewing order...")

            preview_result = await client.call_tool(
                "preview_order",
                {}
            )

            print("\nOrder Preview Result:")
            print(preview_result)

            # 4. Test invalid order tracking
            print("\nTesting track_order...")

            track_result = await client.call_tool(
                "track_order",
                {"order_id": "invalid-id"}
            )

            print(track_result)


            # 5. Test invalid order cancellation
            print("\nTesting cancel_order...")

            cancel_result = await client.call_tool(
                "cancel_order",
                {"order_id": "invalid-id"}
            )

            print(cancel_result)


if __name__ == "__main__":
    asyncio.run(main())


