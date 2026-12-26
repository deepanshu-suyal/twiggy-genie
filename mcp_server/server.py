import os
from mcp.server import MCPServer

from mcp_server.tools.restaurant_tools import register_restaurant_tools
from mcp_server.tools.cart_tools import register_cart_tools
from mcp_server.tools.order_tools import register_order_tools
from mcp_server.tools.profile_tools import register_profile_tools


mcp = MCPServer(
    name="Twiggy Genie",
    instructions="""
    Twiggy Genie is an AI-powered food ordering system.

    It provides:
    - Restaurant search
    - Menu retrieval
    - Cart management
    - Order management
    - User profile management
    - Delivery address updates
    """
)

register_restaurant_tools(mcp)
register_cart_tools(mcp)
register_order_tools(mcp)
register_profile_tools(mcp)


@mcp.tool()
def twiggy_status() -> str:
    """Check whether the MCP server is running successfully."""
    return "Twiggy Genie MCP server is running successfully."


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8001))
    )