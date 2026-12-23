
import asyncio
from mcp import Client


async def main():

    async with Client("http://127.0.0.1:8001/mcp") as client:

        # 1. List available tools
        tools = await client.list_tools()

        print("\nAvailable tools:")
        for tool in tools.tools:
            print("-", tool.name)

        # 2. Search restaurants
        print("\nSearching Bengaluru restaurants...")

        result = await client.call_tool(
            "search_restaurants_tool",
            {"city": "Bengaluru"}
        )

        print("\nRestaurant results:")
        print(result)

        # 3. Get restaurant menu
        print("\nGetting menu for restaurant R001...")

        menu_result = await client.call_tool(
            "get_menu",
            {"restaurant_id": "R001"}
        )

        print("\nRestaurant menu:")
        print(menu_result)


if __name__ == "__main__":
    asyncio.run(main())
