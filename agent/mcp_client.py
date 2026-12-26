
import os
import logging

import httpx2

from dotenv import load_dotenv
from mcp import Client
from mcp.client.streamable_http import streamable_http_client


load_dotenv()

logger = logging.getLogger(__name__)


class TwiggyMCPClient:

    def __init__(self, token: str | None = None):

        self.token = token or os.getenv("TWIGGY_ACCESS_TOKEN")
        self.app_secret = os.getenv("TWIGGY_MCP_APP_SECRET")
        self.server_url = os.getenv("TWIGGY_MCP_SERVER_URL")

        # Validate configuration
        if not self.token:
            raise ValueError("User access token is missing.")

        if not self.app_secret:
            raise ValueError("TWIGGY_MCP_APP_SECRET is missing.")

        if not self.server_url:
            raise ValueError("TWIGGY_MCP_SERVER_URL is missing.")

        if not self.server_url.startswith("https://"):
            raise ValueError("MCP server URL must use HTTPS.")

        self.http_client = None
        self.transport = None
        self.client = None

    async def connect(self):

        try:
            logger.info("Connecting to MCP server: %s", self.server_url)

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

            logger.info("Successfully connected to MCP server.")

            return self

        except Exception:
            logger.exception("MCP connection failed.")

            await self.disconnect()

            raise

    async def disconnect(self):

        if self.client:
            try:
                await self.client.__aexit__(None, None, None)
            except Exception:
                logger.exception("Error closing MCP client.")
            finally:
                self.client = None

        if self.http_client:
            try:
                await self.http_client.aclose()
            except Exception:
                logger.exception("Error closing HTTP client.")
            finally:
                self.http_client = None

        self.transport = None

    async def list_tools(self):

        if not self.client:
            raise RuntimeError("MCP client is not connected.")

        try:
            result = await self.client.list_tools()

            logger.info(
                "MCP tools retrieved successfully. Count: %s",
                len(result.tools)
            )

            return result.tools

        except Exception:
            logger.exception("Failed to retrieve MCP tools.")
            raise

    async def call_tool(self, tool_name, arguments):

        if not self.client:
            raise RuntimeError("MCP client is not connected.")

        try:
            logger.info("Calling MCP tool: %s", tool_name)

            result = await self.client.call_tool(
                tool_name,
                arguments
            )

            if getattr(result, "isError", False):
                logger.error("MCP tool returned an error: %s", tool_name)

            return result

        except Exception:
            logger.exception(
                "MCP tool execution failed: %s",
                tool_name
            )
            raise
