
import os
import json

import httpx2

from dotenv import load_dotenv
from mcp import Client
from mcp.client.streamable_http import streamable_http_client


load_dotenv()


class TwiggyMCPClient:

    def __init__(self):
        self.token = os.getenv("TWIGGY_ACCESS_TOKEN")
        self.app_secret = os.getenv("TWIGGY_MCP_APP_SECRET")
        self.server_url = "http://127.0.0.1:8001/mcp"

        if not self.token:
            raise ValueError(
                "TWIGGY_ACCESS_TOKEN is missing from .env"
            )

        if not self.app_secret:
            raise ValueError(
                "TWIGGY_MCP_APP_SECRET is missing from .env"
            )

        self.http_client = None
        self.transport = None
        self.client = None

    async def connect(self):

        self.http_client = httpx2.AsyncClient(
            headers={
                "Authorization": f"Bearer {self.token}",
                "X-Twiggy-App-Secret": self.app_secret,
            },
            timeout=httpx2.Timeout(
                30.0,
                read=300.0
            )
        )

        self.transport = streamable_http_client(
            self.server_url,
            http_client=self.http_client
        )

        self.client = Client(self.transport)

        await self.client.__aenter__()

        return self

    async def disconnect(self):

        if self.client:
            await self.client.__aexit__(None, None, None)

        if self.http_client:
            await self.http_client.aclose()

    async def list_tools(self):

        if not self.client:
            raise RuntimeError(
                "MCP client is not connected"
            )

        result = await self.client.list_tools()
        return result.tools

    
    async def call_tool(self, tool_name, arguments):

        if not self.client:
            raise RuntimeError(
                "MCP client is not connected"
            )

        result = await self.client.call_tool(
            tool_name,
            arguments
        )

        # Return the complete MCP response.
        # Let agent/tools.py handle tool errors.
        return result



async def main():

    mcp_client = TwiggyMCPClient()

    try:
        await mcp_client.connect()

        print("\nConnected to Twiggy MCP Server!")

        tools = await mcp_client.list_tools()

        print("\nAvailable MCP tools:")

        for tool in tools:
            print("-", tool.name)

        print("\nTesting restaurant search...")

        result = await mcp_client.call_tool(
            "search_restaurants_tool",
            {
                "city": "Bengaluru",
                "cuisine": None
            }
        )

        print("\nRestaurant search result:")

        for item in result.content:
            if hasattr(item, "text"):
                print(item.text)

    finally:
        await mcp_client.disconnect()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
