
import logging
import json

from langchain_core.tools import tool

from agent.mcp_client import TwiggyMCPClient
from agent.request_context import user_access_token


logger = logging.getLogger(__name__)



async def call_mcp(tool_name: str, arguments: dict):

    token = user_access_token.get()

    if not token:
        logger.error("MCP call %s failed: user token missing", tool_name)
        return {
            "success": False,
            "error": "Authentication token is missing."
        }

    try:
        client = TwiggyMCPClient(token=token)
        await client.connect()

        try:
            result = await client.call_tool(
                tool_name,
                arguments
            )

            for item in result.content:
                if hasattr(item, "text"):
                    try:
                        response = json.loads(item.text)
                    except json.JSONDecodeError:
                        response = item.text

                    if result.is_error:
                        logger.error(
                            "MCP tool %s returned an error: %s",
                            tool_name,
                            response.get("error", "Unknown error")
                            if isinstance(response, dict)
                            else "Tool execution failed"
                        )
                        return {
                            "success": False,
                            "error": (
                                response.get("error", "MCP tool execution failed.")
                                if isinstance(response, dict)
                                else str(response)
                            )
                        }

                    if isinstance(response, dict) and response.get("success") is False:
                        logger.error(
                            "MCP tool %s failed: %s",
                            tool_name,
                            response.get("error", "Unknown error")
                        )

                    return response

            if result.is_error:
                logger.error("MCP tool %s returned an empty error", tool_name)
                return {
                    "success": False,
                    "error": f"MCP tool failed: {tool_name}"
                }

            return None

        finally:
            await client.disconnect()

    except Exception:
        logger.exception("MCP connection or tool call failed: %s", tool_name)

        return {
            "success": False,
            "error": f"Unable to execute MCP tool: {tool_name}"
        }


@tool
async def search_restaurants(cuisine: str | None = None):
    """
    Search restaurants in the authenticated user's saved city.
    The backend automatically retrieves the city from the user profile.
    Optionally filter by cuisine.
    """

    return await call_mcp(
        "search_restaurants",
        {
            "cuisine": cuisine
        }
    )


@tool
async def get_menu(restaurant_id: str):
    """Retrieve a restaurant's menu."""

    return await call_mcp(
        "get_menu",
        {"restaurant_id": restaurant_id}
    )


@tool
async def view_cart():
    """View the authenticated user's cart."""

    return await call_mcp("view_cart", {})


@tool
async def add_to_cart(dish_id: str, quantity: int):
    """Add a dish to the authenticated user's cart."""

    if quantity < 1 or quantity > 20:
        return {
            "success": False,
            "error": "Quantity must be between 1 and 20."
        }

    return await call_mcp(
        "add_to_cart",
        {
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


@tool
async def update_delivery_address(address: str):
    """
    Update the authenticated user's delivery address.

    Use this tool when the user explicitly provides or changes
    their delivery address. Never accept a user ID or token
    from the user's message.
    """

    address = address.strip()

    if not address:
        return {
            "success": False,
            "error": "Delivery address cannot be empty."
        }

    if len(address) > 500:
        return {
            "success": False,
            "error": "Delivery address cannot exceed 500 characters."
        }

    return await call_mcp(
        "update_delivery_address",
        {"address": address}
    )


@tool
async def preview_order():
    """Prepare an order preview without exposing its confirmation ID."""

    result = await call_mcp("preview_order", {})

    if not isinstance(result, dict):
        return {
            "success": False,
            "error": "Unexpected preview response."
        }

    if result.get("success") is False or result.get("error"):
        return result

    return {
        "success": True,
        "restaurant_id": result.get("restaurant_id"),
        "restaurant_name": result.get("restaurant_name"),
        "items": result.get("items", []),
        "total_amount": result.get("total_amount"),
        "delivery_address": result.get("delivery_address"),
        "expires_at": result.get("expires_at"),
        "additional_confirmation_required":
            result.get("additional_confirmation_required", False)
    }




@tool
async def track_order(order_id: str):
    """Track an existing food order."""

    return await call_mcp(
        "track_order",
        {"order_id": order_id}
    )


@tool
async def cancel_order(order_id: str):
    """Cancel an order only when explicitly requested."""

    return await call_mcp(
        "cancel_order",
        {"order_id": order_id}
    )



@tool
async def clear_cart():
    """Clear all items from the authenticated user's active cart."""

    return await call_mcp("clear_cart", {})


genie_tools = [
    search_restaurants,
    get_menu,
    view_cart,
    clear_cart,
    add_to_cart,
    update_delivery_address,
    preview_order,
    track_order,
    cancel_order,
]
