
import asyncio
import json
import os

import httpx

from dotenv import load_dotenv
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

load_dotenv()


def parse_result(result):
    """Extract JSON response from MCP tool result."""
    for item in result.content:
        if hasattr(item, "text"):
            try:
                return json.loads(item.text)
            except json.JSONDecodeError:
                return item.text
    return None


async def main():

    token = os.getenv("TWIGGY_ACCESS_TOKEN")

    if not token:
        raise ValueError("Set TWIGGY_ACCESS_TOKEN for a test user.")

    # Intentionally do NOT send X-Twiggy-App-Secret.
    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {token}"},
        timeout=httpx.Timeout(30.0, read=300.0)
    ) as http_client:

        transport = streamable_http_client(
            "http://127.0.0.1:8001/mcp",
            http_client=http_client
        )

        async with Client(transport) as client:

            # 1. List MCP tools
            tools = await client.list_tools()
            tool_names = [tool.name for tool in tools.tools]

            print("\nAvailable tools:")
            for name in tool_names:
                print("-", name)

            assert "record_order_approval" in tool_names
            print("\nInternal approval tool is registered.")

            # 2. Add a test dish
            print("\nAdding test dish...")

            add_result = await client.call_tool(
                "add_to_cart",
                {"dish_id": "D0005", "quantity": 1}
            )
            print(parse_result(add_result))

            # 3. Preview order
            print("\nCreating order preview...")

            preview_result = await client.call_tool(
                "preview_order", {}
            )
            preview = parse_result(preview_result)

            print("\nPreview:")
            print(preview)

            if not isinstance(preview, dict):
                raise RuntimeError("Invalid preview response.")

            confirmation_id = preview.get("confirmation_id")

            if not confirmation_id:
                raise RuntimeError("Confirmation ID is missing.")

            # 4. ATTACK TEST:
            # Try recording approval without the trusted app secret.
            print("\nTesting unauthorized approval recording...")

            approval_result = await client.call_tool(
                "record_order_approval",
                {
                    "confirmation_id": confirmation_id,
                    "stage": "first"
                }
            )

            approval_response = parse_result(approval_result)

            print("\nApproval attack response:")
            print(approval_response)

            approval_error = ""

            if isinstance(approval_response, dict):
                approval_error = str(
                    approval_response.get("error", "")
                ).lower()
            elif isinstance(approval_response, str):
                approval_error = approval_response.lower()

            assert "trusted application authorization required" in approval_error, (
                "SECURITY FAILURE: Approval recording was not rejected "
                "for missing trusted application authorization!"
            )

            print(
                "\nPASS: External client cannot record approval "
                "without the trusted application secret."
            )

            # 5. Try placing the order without approval.
            print("\nTesting direct order placement without approval...")

            attack_result = await client.call_tool(
                "place_order",
                {"confirmation_id": confirmation_id}
            )

            attack_response = parse_result(attack_result)

            print("\nDirect placement response:")
            print(attack_response)

            assert isinstance(attack_response, dict), (
                "Unexpected response from place_order."
            )

            assert attack_response.get("success") is False, (
                "SECURITY FAILURE: Order was placed without approval!"
            )

            error = str(
                attack_response.get("error", "")
            ).lower()

            assert "approval" in error, (
                "Request failed, but not for the expected approval check."
            )

            print(
                "\nPASS: Direct order placement was rejected "
                "without approval."
            )


if __name__ == "__main__":
    asyncio.run(main())
