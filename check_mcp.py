import asyncio
import os
from dotenv import load_dotenv
from agent.mcp_client import TwiggyMCPClient

load_dotenv()

async def main():
    client = TwiggyMCPClient(
        token=os.getenv("TWIGGY_ACCESS_TOKEN")
    )

    try:
        await client.connect()
        tools = await client.list_tools()

        print("\nREGISTERED MCP TOOLS:")
        for item in tools:
            print("-", item.name)

    finally:
        await client.disconnect()

asyncio.run(main())
