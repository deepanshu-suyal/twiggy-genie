
from mcp.server import MCPServer

from mcp_server.tools.restaurant_tools import register_restaurant_tools
from mcp_server.tools.cart_tools import register_cart_tools
from mcp_server.tools.order_tools import register_order_tools

# 1. Initialize MCP server
mcp = MCPServer(
    name="Twiggy Genie",
    instructions="""
    Twiggy Genie is an AI-powered food ordering system.
    It provides restaurant search, menu, cart and order tools.
    """
)


# 2. Register restaurant tools
register_restaurant_tools(mcp)
register_cart_tools(mcp)
register_order_tools(mcp)

# 3. Health-check tool
@mcp.tool()
def twiggy_status() -> str:
    """Check whether the MCP server is running."""
    return "Twiggy Genie MCP server is running successfully."


# 4. Start server
if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8001
    )
