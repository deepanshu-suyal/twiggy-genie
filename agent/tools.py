
import json

from langchain_core.tools import tool

from agent.mcp_client import TwiggyMCPClient



async def call_mcp(tool_name: str, arguments: dict):
    """
    Connect to MCP, execute a tool,
    and return its result without crashing
    on expected business validation errors.
    """

    client = TwiggyMCPClient()

    try:
        await client.connect()

        result = await client.call_tool(
            tool_name,
            arguments
        )

        # Extract MCP response
        for item in result.content:
            if hasattr(item, "text"):
                try:
                    response = json.loads(item.text)
                except json.JSONDecodeError:
                    response = item.text

                if result.is_error:
                    return {
                        "success": False,
                        "error": response
                    }

                return response

        if result.is_error:
            return {
                "success": False,
                "error": f"MCP tool failed: {tool_name}"
            }

        return None

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc)
        }

    finally:
        await client.disconnect()


@tool
async def search_restaurants(
    city: str,
    cuisine: str | None = None
):
    """
    Search restaurants in a city.
    Optionally filter by cuisine.
    """

    return await call_mcp(
        "search_restaurants_tool",
        {
            "city": city,
            "cuisine": cuisine
        }
    )


@tool
async def get_menu(restaurant_id: str):
    """
    Retrieve the menu of a restaurant
    using its restaurant ID.
    """

    return await call_mcp(
        "get_menu",
        {
            "restaurant_id": restaurant_id
        }
    )


@tool
async def view_cart():
    """
    View the authenticated user's current cart.
    This tool does not modify the cart.
    """

    return await call_mcp(
        "view_cart",
        {}
    )


@tool
async def add_to_cart(dish_id: str, quantity: int):
    """
    Add a dish to the authenticated user's cart.

    Use the exact dish ID returned by the restaurant menu.
    Quantity must be a positive integer.
    """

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
async def preview_order():
    """
    Generate a preview of the authenticated user's order.
    Returns order details without exposing the private
    confirmation ID to the language model.
    """

    result = await call_mcp(
        "preview_order",
        {}
    )

    if not isinstance(result, dict):
        return {
            "success": False,
            "error": "Unexpected preview response."
        }

    if result.get("success") is False or result.get("error"):
        return result

    # Do not expose confirmation_id to Gemini.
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
async def track_order(order_id: str) -> str:
    """Track an existing food order using its order ID."""
    return await call_mcp(
        "track_order",
        {"order_id": order_id}
    )

@tool
async def cancel_order(order_id: str):
    """
    Cancel an existing order using its order ID.
    Only cancel when the user explicitly requests cancellation.
    """
    return await call_mcp(
        "cancel_order",
        {
            "order_id": order_id
        }
    )

# Tools available to the Genie Agent
genie_tools = [
    search_restaurants,
    get_menu,
    view_cart,
    add_to_cart,
    preview_order,
    track_order,
    cancel_order,
]

