
import os

import httpx2

from dotenv import load_dotenv
from mcp import Client
from mcp.client.streamable_http import streamable_http_client


load_dotenv()


class TwiggyMCPClient:

    def __init__(self, token: str | None = None):
        self.token = token or os.getenv("TWIGGY_ACCESS_TOKEN")
        self.app_secret = os.getenv("TWIGGY_MCP_APP_SECRET")

        self.server_url = os.getenv(
            "TWIGGY_MCP_SERVER_URL",
            "http://127.0.0.1:8001/mcp"
        )

        if not self.token:
            raise ValueError("User access token is missing.")

        if not self.app_secret:
            raise ValueError("TWIGGY_MCP_APP_SECRET is missing.")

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
            raise RuntimeError("MCP client is not connected")

        result = await self.client.list_tools()
        return result.tools

    async def call_tool(self, tool_name, arguments):

        if not self.client:
            raise RuntimeError("MCP client is not connected")

        return await self.client.call_tool(
            tool_name,
            arguments
        )
